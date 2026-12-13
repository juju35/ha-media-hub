"""WebSocket commands of the panel.

Every signed-in user: the server's state, the Home carousels, search, a title's details, and a request (unless the
administrators keep requests for themselves). Administrators only: approve and decline, a request's advanced options
(server, quality profile, root folder), the Seerr accounts and the settings.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from functools import wraps
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .const import (
    CONF_REQUESTS,
    CONF_UPCOMING_DAYS,
    CONF_USERS,
    DOMAIN,
    MAX_UPCOMING_DAYS,
    MEDIA_TYPES,
    MIN_UPCOMING_DAYS,
    REQUESTS_EVERYONE,
    REQUESTS_FOR,
)
from .hub import MediaHub

Handler = Callable[[HomeAssistant, websocket_api.ActiveConnection, dict[str, Any], MediaHub], Awaitable[None]]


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
        ws_request,
        ws_request_options,
        ws_moderate,
        ws_users,
        ws_save,
        ws_refresh,
    ):
        websocket_api.async_register_command(hass, command)


def _admin(connection: websocket_api.ActiveConnection) -> bool:
    return bool(connection.user and connection.user.is_admin)


def _user_id(connection: websocket_api.ActiveConnection) -> str | None:
    return connection.user.id if connection.user else None


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/state"})
@websocket_api.async_response
@_with_hub
async def ws_state(hass, connection, msg, hub) -> None:
    """Streams, downloads, coming up, requests, disks, libraries, services; the settings for administrators."""
    connection.send_result(msg["id"], hub.state(admin=_admin(connection), user_id=_user_id(connection)))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/home", vol.Optional("language"): str})
@websocket_api.async_response
@_with_hub
async def ws_home(hass, connection, msg, hub) -> None:
    connection.send_result(msg["id"], await hub.home(msg.get("language")))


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
    connection.send_result(msg["id"], {"results": await hub.search(msg["query"].strip(), msg.get("language"))})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/details",
        vol.Required("media_type"): vol.In(MEDIA_TYPES),
        vol.Required("tmdb_id"): vol.All(int, vol.Range(min=1)),
        vol.Optional("language"): str,
    }
)
@websocket_api.async_response
@_with_hub
async def ws_details(hass, connection, msg, hub) -> None:
    connection.send_result(msg["id"], await hub.details(msg["media_type"], msg["tmdb_id"], msg.get("language")))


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
    }
)
@websocket_api.async_response
@_with_hub
async def ws_save(hass, connection, msg, hub) -> None:
    await hub.save({k: v for k, v in msg.items() if k in (CONF_REQUESTS, CONF_UPCOMING_DAYS, CONF_USERS)})
    connection.send_result(msg["id"], {"saved": True})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/refresh"})
@websocket_api.async_response
@_with_hub
async def ws_refresh(hass, connection, msg, hub) -> None:
    """Read the state again now (at most every few seconds, whoever asks)."""
    await hub.async_refresh_soon()
    connection.send_result(msg["id"], hub.state(admin=_admin(connection), user_id=_user_id(connection)))
