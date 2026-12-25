"""WebSocket commands of the panel.

Every signed-in user: the server's state, the Home carousels, search, a title's details, and a request (unless the
administrators keep requests for themselves). Administrators only: approve and decline, a request's advanced options
(server, quality profile, root folder), the Seerr accounts and the settings.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from functools import wraps
from typing import Any

import voluptuous as vol
from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from . import collect
from .const import (
    AGE_LIMITS,
    BROWSE_DECADES,
    BROWSE_MAX_PAGE,
    BROWSE_RANKINGS,
    BROWSE_RATINGS,
    CONF_DISK_ALERT,
    CONF_LIMITS,
    CONF_NOTIFY,
    CONF_PHONE_HEADER,
    CONF_REQUESTS,
    CONF_UPCOMING_DAYS,
    CONF_USERS,
    DOMAIN,
    ISSUE_KINDS,
    MAX_UPCOMING_DAYS,
    MEDIA_TYPES,
    MIN_UPCOMING_DAYS,
    PHONE_HEADERS,
    REQUESTS_EVERYONE,
    REQUESTS_FOR,
)
from .hub import MediaHub

Handler = Callable[[HomeAssistant, websocket_api.ActiveConnection, dict[str, Any], MediaHub], Awaitable[None]]


# A title of the panel: its type, its TMDB id and the language to read it in.
_TITLE = {
    vol.Required("media_type"): vol.In(MEDIA_TYPES),
    vol.Required("tmdb_id"): vol.All(int, vol.Range(min=1)),
    vol.Optional("language"): str,
}


def _hub(hass: HomeAssistant) -> MediaHub | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    return None


def _with_hub(func: Handler) -> Callable[[HomeAssistant, websocket_api.ActiveConnection, dict[str, Any]], Any]:
    """The loaded hub, or a not_loaded error; a Home Assistant error becomes the command's error."""

    @wraps(func)
    async def wrapper(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
        hub = _hub(hass)
        if hub is None:
            connection.send_error(msg["id"], "not_loaded", "Media Hub is not set up")
            return
        try:
            await func(hass, connection, msg, hub)
        except HomeAssistantError as err:
            connection.send_error(msg["id"], "failed", str(err) or type(err).__name__)

    return wrapper


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    for command in (
        ws_state,
        ws_home,
        ws_search,
        ws_details,
        ws_play,
        ws_request,
        ws_request_options,
        ws_moderate,
        ws_users,
        ws_save,
        ws_refresh,
        ws_related,
        ws_collection,
        ws_person,
        ws_filters,
        ws_browse,
        ws_me,
        ws_manage,
        ws_report,
        ws_issue_status,
        ws_torrent,
        ws_downloader_control,
    ):
        websocket_api.async_register_command(hass, command)


def _admin(connection: websocket_api.ActiveConnection) -> bool:
    return bool(connection.user and connection.user.is_admin)


def _user_id(connection: websocket_api.ActiveConnection) -> str | None:
    return connection.user.id if connection.user else None


def _limit(hub: MediaHub, connection: websocket_api.ActiveConnection) -> int | None:
    """The parental limit of the connected user (None for administrators and users without one)."""
    return hub.limit_for(_user_id(connection), _admin(connection))


async def _blocked(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], hub: MediaHub
) -> bool:
    """Reject a title that exceeds the connected user's parental limit."""
    if (limit := _limit(hub, connection)) is not None:
        details = await hub.details(msg["media_type"], msg["tmdb_id"], hass.config.language, limit)
        if details["blocked"]:
            connection.send_error(msg["id"], websocket_api.ERR_UNAUTHORIZED, "Beyond this user's age limit")
            return True
    return False


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/state"})
@websocket_api.async_response
@_with_hub
async def ws_state(hass, connection, msg, hub) -> None:
    """Streams, downloads, coming up, requests, disks, libraries, services; the settings for administrators."""
    connection.send_result(msg["id"], await hub.async_state(admin=_admin(connection), user_id=_user_id(connection)))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/home", vol.Optional("language"): str})
@websocket_api.async_response
@_with_hub
async def ws_home(hass, connection, msg, hub) -> None:
    connection.send_result(msg["id"], await hub.home(msg.get("language"), _limit(hub, connection)))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/search",
        vol.Required("query"): vol.All(str, vol.Length(min=1, max=100)),
        vol.Optional("language"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_search(hass, connection, msg, hub) -> None:
    connection.send_result(
        msg["id"], await hub.search(msg["query"].strip(), msg.get("language"), _limit(hub, connection))
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/details", **_TITLE})
@websocket_api.async_response
@_with_hub
async def ws_details(hass, connection, msg, hub) -> None:
    details = await hub.details(msg["media_type"], msg["tmdb_id"], msg.get("language"), _limit(hub, connection))
    ids = details.pop("play_ids", {})
    details["players"] = _players(hass, connection, details, ids)
    connection.send_result(msg["id"], details)


def _players(hass, connection, details, ids):
    if details.get("blocked") or details.get("status") != "available" or not ids:
        return []
    permissions = connection.user.permissions
    return [
        p
        for p in collect.players(hass, ids)
        if all(permissions.check_entity(p["entity_id"], action) for action in (POLICY_READ, POLICY_CONTROL))
    ]


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/play", **_TITLE, vol.Required("player"): str})
@websocket_api.async_response
@_with_hub
async def ws_play(hass, connection, msg, hub) -> None:
    """Resolve the title and recheck permissions and availability at the time of playback."""
    details = await hub.details(msg["media_type"], msg["tmdb_id"], msg.get("language"), _limit(hub, connection))
    ids = details.get("play_ids", {})
    target = next((p for p in _players(hass, connection, details, ids) if p["entity_id"] == msg["player"]), None)
    if not target:
        connection.send_error(msg["id"], "not_available", "No compatible player for this title")
        return
    if target["platform"] == "plex":
        kind, content = "plex", json.dumps({"rating_key": int(ids["plex"])})
    else:
        kind, content = ("movie" if msg["media_type"] == "movie" else "tvshow"), ids["jellyfin"]
    await hass.services.async_call(
        "media_player",
        "play_media",
        {
            "entity_id": target["entity_id"],
            "media_content_type": kind,
            "media_content_id": content,
        },
        blocking=True,
        context=connection.context(msg),
    )
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/request",
        vol.Required("media_type"): vol.In(MEDIA_TYPES),
        vol.Required("tmdb_id"): vol.All(int, vol.Range(min=1)),
        vol.Optional("seasons"): [vol.All(int, vol.Range(min=1))],
        vol.Optional("is_4k", default=False): bool,
        vol.Optional("server_id"): int,
        vol.Optional("profile_id"): int,
        vol.Optional("root_folder"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_request(hass, connection, msg, hub) -> None:
    """A request, made for the user's Seerr account. The advanced options are the administrators' only."""
    admin = _admin(connection)
    if not admin and hub.options.get(CONF_REQUESTS, REQUESTS_EVERYONE) != REQUESTS_EVERYONE:
        connection.send_error(msg["id"], websocket_api.ERR_UNAUTHORIZED, "Requests are for the administrators")
        return
    advanced = {k: msg.get(k) for k in ("is_4k", "server_id", "profile_id", "root_folder")} if admin else {}
    if await _blocked(hass, connection, msg, hub):
        return
    result = await hub.request(
        msg["media_type"],
        msg["tmdb_id"],
        user_id=_user_id(connection),
        admin=admin,
        seasons=msg.get("seasons"),
        **advanced,
    )
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/request_options", vol.Required("media_type"): vol.In(MEDIA_TYPES)}
)
@websocket_api.async_response
@_with_hub
async def ws_request_options(hass, connection, msg, hub) -> None:
    connection.send_result(msg["id"], await hub.request_options(msg["media_type"]))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/moderate",
        vol.Required("request_id"): vol.All(int, vol.Range(min=1)),
        vol.Required("approve"): bool,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_moderate(hass, connection, msg, hub) -> None:
    await hub.moderate(msg["request_id"], msg["approve"])
    connection.send_result(msg["id"], {"done": True})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/users"})
@websocket_api.async_response
@_with_hub
async def ws_users(hass, connection, msg, hub) -> None:
    """The Home Assistant users (people, no system users) and the Seerr accounts, for the Settings tab."""
    users = [
        {"id": u.id, "name": u.name or "", "admin": u.is_admin}
        for u in await hass.auth.async_get_users()
        if not u.system_generated and u.is_active
    ]
    seerr = await hub.seerr_users() if hub.client else []
    connection.send_result(msg["id"], {"ha": sorted(users, key=lambda u: u["name"].lower()), "seerr": seerr})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save",
        vol.Optional(CONF_REQUESTS): vol.In(REQUESTS_FOR),
        vol.Optional(CONF_UPCOMING_DAYS): vol.All(int, vol.Range(min=MIN_UPCOMING_DAYS, max=MAX_UPCOMING_DAYS)),
        vol.Optional(CONF_USERS): {str: vol.Any(None, "", vol.All(int, vol.Range(min=1)))},
        vol.Optional(CONF_LIMITS): {str: vol.Any(None, "", vol.In(AGE_LIMITS))},
        vol.Optional(CONF_NOTIFY): bool,
        vol.Optional(CONF_PHONE_HEADER): vol.In(PHONE_HEADERS),
        vol.Optional(CONF_DISK_ALERT): vol.All(vol.Coerce(float), vol.Range(min=0, max=100000)),
    }
)
@websocket_api.async_response
@_with_hub
async def ws_save(hass, connection, msg, hub) -> None:
    keys = (CONF_REQUESTS, CONF_UPCOMING_DAYS, CONF_USERS, CONF_LIMITS, CONF_NOTIFY, CONF_DISK_ALERT, CONF_PHONE_HEADER)
    await hub.save({k: v for k, v in msg.items() if k in keys})
    connection.send_result(msg["id"], {"saved": True})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/refresh"})
@websocket_api.async_response
@_with_hub
async def ws_refresh(hass, connection, msg, hub) -> None:
    """Read the state again now (at most every few seconds, whoever asks)."""
    await hub.async_refresh_soon()
    connection.send_result(msg["id"], await hub.async_state(admin=_admin(connection), user_id=_user_id(connection)))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/related", **_TITLE})
@websocket_api.async_response
@_with_hub
async def ws_related(hass, connection, msg, hub) -> None:
    """Titles like this one (a title's page)."""
    found = await hub.related(msg["media_type"], msg["tmdb_id"], msg.get("language"), _limit(hub, connection))
    connection.send_result(msg["id"], {"results": found})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/collection",
        vol.Required("collection_id"): vol.All(int, vol.Range(min=1)),
        vol.Optional("language"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_collection(hass, connection, msg, hub) -> None:
    """A movie collection's films (a title's page)."""
    result = await hub.collection(msg["collection_id"], msg.get("language"), _limit(hub, connection))
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/person",
        vol.Required("person_id"): vol.All(int, vol.Range(min=1)),
        vol.Optional("language"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_person(hass, connection, msg, hub) -> None:
    connection.send_result(msg["id"], await hub.person(msg["person_id"], msg.get("language"), _limit(hub, connection)))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/filters",
        vol.Required("media_type"): vol.In(MEDIA_TYPES),
        vol.Optional("language"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_filters(hass, connection, msg, hub) -> None:
    """The genres and streaming platforms to browse by."""
    connection.send_result(msg["id"], await hub.filters(msg["media_type"], msg.get("language")))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/browse",
        vol.Required("media_type"): vol.In(MEDIA_TYPES),
        vol.Optional("ranking", default="popular"): vol.In(BROWSE_RANKINGS),
        vol.Optional("genre"): vol.All(int, vol.Range(min=1)),
        vol.Optional("provider"): vol.All(int, vol.Range(min=1)),
        vol.Optional("decade"): vol.In(BROWSE_DECADES),
        vol.Optional("min_rating"): vol.In(BROWSE_RATINGS),
        vol.Optional("page", default=1): vol.All(int, vol.Range(min=1, max=BROWSE_MAX_PAGE)),
        vol.Optional("language"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_browse(hass, connection, msg, hub) -> None:
    found = await hub.browse(
        msg["media_type"],
        ranking=msg["ranking"],
        genre=msg.get("genre"),
        provider=msg.get("provider"),
        decade=msg.get("decade"),
        min_rating=msg.get("min_rating"),
        page=msg["page"],
        language=msg.get("language"),
        limit=_limit(hub, connection),
    )
    connection.send_result(msg["id"], found)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/me"})
@websocket_api.async_response
@_with_hub
async def ws_me(hass, connection, msg, hub) -> None:
    """The user's Seerr account and request quota (the Requests tab's "Mine")."""
    connection.send_result(msg["id"], await hub.me(_user_id(connection)))


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/manage",
        vol.Required("request_id"): vol.All(int, vol.Range(min=1)),
        vol.Required("action"): vol.In(("retry", "delete", "update")),
        vol.Optional("media_type"): vol.In(MEDIA_TYPES),
        vol.Optional("seasons"): [vol.All(int, vol.Range(min=1))],
        vol.Optional("server_id"): int,
        vol.Optional("profile_id"): int,
        vol.Optional("root_folder"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_manage(hass, connection, msg, hub) -> None:
    """Retry a failed request, delete a request, or change its seasons, server, quality profile or root folder."""
    body = None
    if msg["action"] == "update":
        body = {"mediaType": msg.get("media_type", "movie")}
        for key, name in (
            ("seasons", "seasons"),
            ("server_id", "serverId"),
            ("profile_id", "profileId"),
            ("root_folder", "rootFolder"),
        ):
            if msg.get(key) not in (None, "", []):
                body[name] = msg[key]
    await hub.manage(msg["request_id"], msg["action"], body)
    connection.send_result(msg["id"], {"done": True})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/report",
        vol.Required("media_type"): vol.In(MEDIA_TYPES),
        vol.Required("tmdb_id"): vol.All(int, vol.Range(min=1)),
        vol.Required("kind"): vol.In(tuple(ISSUE_KINDS)),
        vol.Required("message"): vol.All(str, vol.Length(min=1, max=2000)),
        vol.Optional("season"): vol.All(int, vol.Range(min=0)),
        vol.Optional("episode"): vol.All(int, vol.Range(min=0)),
    }
)
@websocket_api.async_response
@_with_hub
async def ws_report(hass, connection, msg, hub) -> None:
    """Report a problem with a title (every user): a Seerr issue, signed with the user's name."""
    if await _blocked(hass, connection, msg, hub):
        return
    result = await hub.report(
        msg["media_type"],
        msg["tmdb_id"],
        kind=msg["kind"],
        message=msg["message"],
        reporter=connection.user.name if connection.user else None,
        limited_id=None if _admin(connection) else _user_id(connection) or "",
        season=msg.get("season"),
        episode=msg.get("episode"),
    )
    connection.send_result(msg["id"], result)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/issue_status",
        vol.Required("issue_id"): vol.All(int, vol.Range(min=1)),
        vol.Required("resolved"): bool,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_issue_status(hass, connection, msg, hub) -> None:
    await hub.issue_status(msg["issue_id"], msg["resolved"])
    connection.send_result(msg["id"], {"done": True})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/torrent",
        vol.Required("entry_id"): str,
        vol.Required("torrent_id"): vol.All(int, vol.Range(min=0)),
        vol.Required("start"): bool,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_torrent(hass, connection, msg, hub) -> None:
    """Pause or resume a Transmission transfer."""
    await hub.torrent(msg["entry_id"], msg["torrent_id"], msg["start"])
    connection.send_result(msg["id"], {"done": True})


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/downloader_control",
        vol.Required("entity_id"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_downloader_control(hass, connection, msg, hub) -> None:
    """Pause/resume SABnzbd or toggle a torrent client's alternative speed limit."""
    await hub.downloader_control(msg["entity_id"])
    connection.send_result(msg["id"], {"done": True})
