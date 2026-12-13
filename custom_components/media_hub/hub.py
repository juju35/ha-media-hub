"""The hub: reads the server's state every minute (from Home Assistant and from Seerr) and answers the panel."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from . import collect
from .const import (
    CAROUSEL_SIZE,
    CONF_REQUESTS,
    CONF_SEERR_KEY,
    CONF_SEERR_URL,
    CONF_UPCOMING_DAYS,
    CONF_USERS,
    CONF_VERIFY_SSL,
    DEFAULT_UPCOMING_DAYS,
    DISCOVER,
    DOMAIN,
    MAX_UPCOMING_DAYS,
    MEDIA_TYPES,
    MIN_UPCOMING_DAYS,
    REFRESH_SECONDS,
    REQUESTS_EVERYONE,
    SIGNAL_UPDATED,
    VERSION,
)
from .seerr import SeerrAuthError, SeerrClient, SeerrError

_LOGGER = logging.getLogger(__name__)

# "Everyone else": the Seerr user the requests of the Home Assistant users left out of the list are made for.
OTHERS = "*"
# A refresh asked from the panel within this many seconds of the last one returns the state already read.
REFRESH_MIN_SECONDS = 10


class MediaHub:
    """One per config entry (single_config_entry)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.client: SeerrClient | None = None
        self.data: dict[str, Any] = {}
        self.seerr: dict[str, Any] = {"configured": False}
        self.stamp = ""
        self._refreshed = 0.0
        self._unsub: CALLBACK_TYPE | None = None
        self._lock = asyncio.Lock()
        self._build_client()

    # ── Settings ──

    @property
    def options(self) -> dict[str, Any]:
        return {**self.entry.data, **self.entry.options}

    @property
    def days(self) -> int:
        try:
            days = int(self.options.get(CONF_UPCOMING_DAYS, DEFAULT_UPCOMING_DAYS))
        except (TypeError, ValueError):
            days = DEFAULT_UPCOMING_DAYS
        return max(MIN_UPCOMING_DAYS, min(MAX_UPCOMING_DAYS, days))

    def _client_settings(self) -> tuple[str, str, bool]:
        opts = self.options
        return (
            str(opts.get(CONF_SEERR_URL) or ""),
            str(opts.get(CONF_SEERR_KEY) or ""),
            bool(opts.get(CONF_VERIFY_SSL, True)),
        )

    def _build_client(self) -> None:
        self._settings = self._client_settings()
        opts = self.options
        url, key = str(opts.get(CONF_SEERR_URL) or ""), str(opts.get(CONF_SEERR_KEY) or "")
        if not url or not key:
            self.client = None
            self.seerr = {"configured": False}
            return
        verify = bool(opts.get(CONF_VERIFY_SSL, True))
        self.client = SeerrClient(async_get_clientsession(self.hass, verify_ssl=verify), url, key, verify)
        self.seerr = {"configured": True, "url": self.client.url, "ok": None}

    @callback
    def async_options_updated(self) -> None:
        """New options: a new Seerr client only when its address, key or certificate check changed (a new client
        starts with an empty cache); the state is read again either way (the days ahead may have changed)."""
        if self._client_settings() != self._settings:
            self._build_client()
        self.hass.async_create_task(self.async_refresh())

    # ── Life ──

    async def async_start(self) -> None:
        await self.async_refresh()
        self._unsub = async_track_time_interval(
            self.hass, self._tick, timedelta(seconds=REFRESH_SECONDS), name=f"{DOMAIN} refresh"
        )

    async def _tick(self, _now: Any) -> None:
        await self.async_refresh()

    async def async_unload(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None

    async def async_refresh_soon(self) -> None:
        """A refresh asked from the panel: skipped when the last one is under REFRESH_MIN_SECONDS old."""
        if time.monotonic() - self._refreshed >= REFRESH_MIN_SECONDS:
            await self.async_refresh()

    async def async_refresh(self) -> None:
        """Read everything again; the sensors and the panel follow when something changed."""
        async with self._lock:
            self._refreshed = time.monotonic()
            hass = self.hass
            data: dict[str, Any] = {}
            readers = {
                "streams": lambda: collect.streams(hass),
                "disks": lambda: collect.disks(hass),
                "libraries": lambda: collect.libraries(hass),
                "services": lambda: collect.services(hass),
                "found": lambda: collect.found(hass),
            }
            for name, read in readers.items():
                try:
                    data[name] = read()
                except Exception:
                    _LOGGER.exception("Could not read the %s", name)
                    data[name] = [] if name != "streams" else {"sessions": [], "tautulli": None, "users": []}
            for name, read in (("upcoming", collect.upcoming(hass, self.days)), ("downloads", collect.downloads(hass))):
                try:
                    data[name] = await read
                except Exception:
                    _LOGGER.exception("Could not read the %s", name)
                    data[name] = [] if name == "upcoming" else {"items": [], "speeds": [], "counts": []}
            data["requests"], data["request_counts"] = await self._requests()
            self.data = data
            digest = hashlib.sha1(json.dumps(data, sort_keys=True, default=str).encode(), usedforsecurity=False)
            stamp = digest.hexdigest()[:12]
            if stamp != self.stamp:
                self.stamp = stamp
                async_dispatcher_send(hass, SIGNAL_UPDATED)

    async def _requests(self) -> tuple[list[dict[str, Any]], dict[str, int]]:
        if self.client is None:
            return [], {}
        try:
            items, counts = await asyncio.gather(
                self.client.requests(self.hass.config.language), self.client.request_count()
            )
            if not self.seerr.get("version"):
                status = await self.client.status()
                self.seerr["version"] = status.get("version")
            self.seerr.update({"ok": True, "error": None})
            return items, counts
        except SeerrAuthError:
            self.seerr.update({"ok": False, "error": "invalid_auth"})
        except SeerrError as err:
            self.seerr.update({"ok": False, "error": "cannot_connect"})
            _LOGGER.debug("Seerr unreachable: %s", err)
        return self.data.get("requests", []), self.data.get("request_counts", {})

    # ── Counts (sensors) ──

    @property
    def pending(self) -> int:
        counts = self.data.get("request_counts") or {}
        if "pending" in counts:
            return int(counts["pending"])
        return sum(r.get("status") == "pending" for r in self.data.get("requests", []))

    @property
    def streaming(self) -> int:
        streams = self.data.get("streams") or {}
        totals = streams.get("tautulli") or {}
        return max(len(streams.get("sessions") or []), int(totals.get("count") or 0))

    @property
    def downloading(self) -> int:
        return len((self.data.get("downloads") or {}).get("items") or [])

    # ── Panel ──

    def can_request(self, *, admin: bool, user_id: str | None) -> bool:
        """Whether a user may request: Seerr set up; an administrator always; anyone else when requests are open to
        everyone and they request as a Seerr account (their own, or "everyone else"), never as the API key's."""
        if self.client is None:
            return False
        if admin:
            return True
        open_to_all = self.options.get(CONF_REQUESTS, REQUESTS_EVERYONE) == REQUESTS_EVERYONE
        return open_to_all and self.seerr_user(user_id) is not None

    def state(self, *, admin: bool, user_id: str | None = None) -> dict[str, Any]:
        opts = self.options
        out = {
            "version": VERSION,
            "stamp": self.stamp,
            "now": dt_util.now().isoformat(),
            "seerr": {k: v for k, v in self.seerr.items() if admin or k != "url"},
            "admin": admin,
            "can_request": self.can_request(admin=admin, user_id=user_id),
            # Open to everyone, but this user has no Seerr account to request as: the panel says so.
            "needs_account": not admin
            and self.client is not None
            and opts.get(CONF_REQUESTS, REQUESTS_EVERYONE) == REQUESTS_EVERYONE
            and self.seerr_user(user_id) is None,
            "days": self.days,
            "counts": {"streams": self.streaming, "pending": self.pending, "downloads": self.downloading},
            **self.data,
        }
        if admin:
            out["options"] = {
                CONF_REQUESTS: opts.get(CONF_REQUESTS, REQUESTS_EVERYONE),
                CONF_UPCOMING_DAYS: self.days,
                CONF_USERS: dict(opts.get(CONF_USERS) or {}),
            }
        return out

    def _seerr(self) -> SeerrClient:
        if self.client is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_seerr")
        return self.client

    async def home(self, language: str | None) -> dict[str, Any]:
        """The Home tab's carousels: recently added, then Seerr's discover lists."""
        client = self._seerr()
        names = ["recent", *DISCOVER]
        reads = [client.recently_added(language, CAROUSEL_SIZE), *(client.discover(k, language) for k in DISCOVER)]
        found = await asyncio.gather(*reads, return_exceptions=True)
        rows = {}
        for name, result in zip(names, found, strict=True):
            if isinstance(result, BaseException):
                _LOGGER.debug("Seerr %s failed: %s", name, result)
                rows[name] = []
            else:
                rows[name] = result[:CAROUSEL_SIZE]
        return rows

    async def search(self, query: str, language: str | None) -> list[dict[str, Any]]:
        try:
            return await self._seerr().search(query, language)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err

    async def details(self, media_type: str, tmdb_id: int, language: str | None) -> dict[str, Any]:
        if media_type not in MEDIA_TYPES:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="bad_media_type")
        try:
            return await self._seerr().details(media_type, tmdb_id, language)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err

    async def request_options(self, media_type: str) -> dict[str, Any]:
        """The servers, quality profiles and root folders a request can go to (administrators)."""
        try:
            return {"servers": await self._seerr().services(media_type)}
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err

    def seerr_user(self, ha_user_id: str | None) -> int | None:
        """The Seerr user a Home Assistant user requests as: their own line, else "everyone else", else the API key's
        user (Seerr's administrator)."""
        users = self.options.get(CONF_USERS) or {}
        value = users.get(ha_user_id or "") if ha_user_id else None
        if value in (None, ""):
            value = users.get(OTHERS)
        try:
            return int(value) if value not in (None, "") else None
        except (TypeError, ValueError):
            return None

    async def request(
        self,
        media_type: str,
        tmdb_id: int,
        *,
        user_id: str | None,
        admin: bool = True,
        seasons: list[int] | None = None,
        is_4k: bool = False,
        server_id: int | None = None,
        profile_id: int | None = None,
        root_folder: str | None = None,
    ) -> dict[str, Any]:
        if media_type not in MEDIA_TYPES:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="bad_media_type")
        body: dict[str, Any] = {"mediaType": media_type, "mediaId": int(tmdb_id), "is4k": bool(is_4k)}
        if media_type == "tv":
            body["seasons"] = sorted({int(s) for s in seasons}) if seasons else "all"
        extra = (("serverId", server_id), ("profileId", profile_id), ("rootFolder", root_folder))
        body.update({key: value for key, value in extra if value not in (None, "")})
        seerr_user = self.seerr_user(user_id)
        if seerr_user is not None:
            body["userId"] = seerr_user
        elif not admin:
            # Never as the API key's account (Seerr's administrator: auto-approved) for someone who is not an
            # administrator in Home Assistant.
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_seerr_account")
        try:
            result = await self._seerr().create_request(body)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        self.hass.async_create_task(self.async_refresh())
        return result

    async def moderate(self, request_id: int, approve: bool) -> None:
        client = self._seerr()
        try:
            await (client.approve(request_id) if approve else client.decline(request_id))
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_refresh()

    async def seerr_users(self) -> list[dict[str, Any]]:
        try:
            return await self._seerr().users()
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err

    async def save(self, changes: dict[str, Any]) -> None:
        """The panel's Settings tab: who may request, the days ahead, the users' Seerr accounts."""
        options = {**self.entry.options}
        if CONF_REQUESTS in changes:
            options[CONF_REQUESTS] = changes[CONF_REQUESTS]
        if CONF_UPCOMING_DAYS in changes:
            options[CONF_UPCOMING_DAYS] = int(changes[CONF_UPCOMING_DAYS])
        if CONF_USERS in changes:
            options[CONF_USERS] = {str(k): v for k, v in changes[CONF_USERS].items() if v not in (None, "")}
        self.hass.config_entries.async_update_entry(self.entry, options=options)
