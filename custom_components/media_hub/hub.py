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
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.util import dt as dt_util

from . import announce, collect, history
from .const import (
    BROWSE_MAX_PAGE,
    BROWSE_RATED_VOTES,
    BROWSE_RATING_VOTES,
    BROWSE_RECENT_VOTES,
    BROWSE_TRENDING,
    BROWSE_WINDOW_DAYS,
    CAROUSEL_SIZE,
    CONF_DISK_ALERT,
    CONF_LIMITS,
    CONF_NOTIFY,
    CONF_PHONE_HEADER,
    CONF_REQUESTS,
    CONF_SEERR_KEY,
    CONF_SEERR_URL,
    CONF_UPCOMING_DAYS,
    CONF_USERS,
    CONF_VERIFY_SSL,
    DEFAULT_DISK_ALERT,
    DEFAULT_NOTIFY,
    DEFAULT_UPCOMING_DAYS,
    DISCOVER,
    DOMAIN,
    ISSUE_KINDS,
    MAX_UPCOMING_DAYS,
    MEDIA_TYPES,
    MIN_UPCOMING_DAYS,
    PLAYERS,
    REFRESH_SECONDS,
    REPAIR_SEERR_AUTH,
    REQUESTS_EVERYONE,
    SIGNAL_UPDATED,
    VERSION,
)
from .parental import age_for, allowed
from .seerr import SeerrAuthError, SeerrClient, SeerrError

_LOGGER = logging.getLogger(__name__)


def _no_history() -> dict[str, list]:
    """An empty download history: what a user who is not an administrator gets, or a failed read."""
    return {"items": [], "apps": [], "errors": []}


# "Everyone else": the Seerr user the requests of the Home Assistant users left out of the list are made for.
OTHERS = "*"
# What only the administrators see of a request.
ADMIN_REQUEST_KEYS = ("server_id", "profile_id", "root_folder")
# The problems a user who is not an administrator may report within REPORTS_WINDOW seconds.
REPORTS_MAX = 5
REPORTS_WINDOW = 600
# A refresh asked from the panel within this many seconds of the last one returns the state already read.
REFRESH_MIN_SECONDS = 10
# Signs an issue reported from the panel (made with the API key, so Seerr shows Seerr's administrator as its author).
TITLE_SUFFIX = "via Media Hub"
# Titles whose rating is looked up at once (parental control reads each title's details, cached 12 hours).
RATING_LOOKUPS = 8
# A free space's unit, in GB.
# Seerr's webhook: the read waits this long after the last call (seconds).
WEBHOOK_DELAY = 3
# Media player state changes: debounce stream refreshes (seconds).
STREAMS_DELAY = 1
_GB = {"B": 1e-9, "KB": 1e-6, "MB": 1e-3, "GB": 1, "TB": 1e3, "KIB": 1.024e-6, "MIB": 1.048576e-3, "GIB": 1.073741824,
       "TIB": 1099.511627776}  # fmt: skip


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
        self._reports: dict[str, list[float]] = {}  # user id -> when their last problems were reported
        # The requests of the previous read (None until a first read: no event for what was already there).
        self._previous: list[dict[str, Any]] | None = None
        self._ratings = asyncio.Semaphore(RATING_LOOKUPS)
        self._unsub: CALLBACK_TYPE | None = None
        self._unsub_streams: CALLBACK_TYPE | None = None
        self._pending: CALLBACK_TYPE | None = None  # a webhook's refresh, waiting for the burst to end
        self._pending_streams: CALLBACK_TYPE | None = None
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
        self._previous = None  # another Seerr: its requests are not new, nothing to compare them with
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
        self._unsub_streams = self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state_changed)

    async def _tick(self, _now: Any) -> None:
        await self.async_refresh()

    async def async_unload(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None
        if self._unsub_streams:
            self._unsub_streams()
            self._unsub_streams = None
        if self._pending:
            self._pending()
            self._pending = None
        if self._pending_streams:
            self._pending_streams()
            self._pending_streams = None
        ir.async_delete_issue(self.hass, DOMAIN, REPAIR_SEERR_AUTH)

    @callback
    def _on_state_changed(self, event: Event) -> None:
        entity_id = event.data.get("entity_id", "")
        if not entity_id.startswith("media_player."):
            return
        entry = er.async_get(self.hass).async_get(entity_id)
        if entry is None or entry.platform not in PLAYERS:
            return
        if self._pending_streams:
            self._pending_streams()

        @callback
        def _run(_now: Any) -> None:
            self._pending_streams = None
            self.hass.async_create_task(self._async_refresh_streams())

        self._pending_streams = async_call_later(self.hass, STREAMS_DELAY, _run)

    async def _async_refresh_streams(self) -> None:
        async with self._lock:
            if not self.data:
                return
            try:
                self.data["streams"] = collect.streams(self.hass)
            except Exception:
                _LOGGER.exception("Could not read the streams")
                return
            self._update_stamp()

    def _update_stamp(self) -> None:
        # What the entities and the panel show: the state read, whether Seerr answers, the disk alert's threshold.
        shown = json.dumps([self.data, self.seerr, self.disk_alert], sort_keys=True, default=str)
        digest = hashlib.sha1(shown.encode(), usedforsecurity=False)
        stamp = digest.hexdigest()[:12]
        if stamp != self.stamp:
            self.stamp = stamp
            async_dispatcher_send(self.hass, SIGNAL_UPDATED)

    @callback
    def async_refresh_later(self) -> None:
        """A refresh asked by Seerr's webhook: one read WEBHOOK_DELAY after the last call, so a burst of
        notifications (a season's episodes, a batch of approvals) makes one read, and a stranger posting to the URL
        can't make the hub hammer Seerr."""
        if self._pending:
            self._pending()

        @callback
        def _run(_now: Any) -> None:
            self._pending = None
            self.hass.async_create_task(self.async_refresh())

        self._pending = async_call_later(self.hass, WEBHOOK_DELAY, _run)

    async def async_refresh_soon(self) -> None:
        """A refresh asked from the panel: skipped when the last one is under REFRESH_MIN_SECONDS old."""
        if time.monotonic() - self._refreshed >= REFRESH_MIN_SECONDS:
            await self.async_refresh()

    async def async_refresh(self) -> None:
        """Read everything again; the sensors and the panel follow when something changed."""
        async with self._lock:
            self._refreshed = time.monotonic()
            hass = self.hass
            client = self.client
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
            names = ("upcoming", "downloads", "history", "requests")
            empty = {
                "upcoming": [],
                "downloads": {"items": [], "speeds": [], "counts": [], "controls": []},
                "history": _no_history(),
                "requests": (self.data.get("requests", []), self.data.get("request_counts", {})),
            }
            results = await asyncio.gather(
                collect.upcoming(hass, self.days),
                collect.downloads(hass),
                history.download_history(hass),
                self._requests(),
                return_exceptions=True,
            )
            for name, result in zip(names, results, strict=True):
                if isinstance(result, BaseException):
                    _LOGGER.exception("Could not read the %s", name, exc_info=result)
                    value = empty[name]
                else:
                    value = result
                if name == "requests":
                    data["requests"], data["request_counts"] = value
                else:
                    data[name] = value
            data["issues"] = await self._issues()
            self.data = data
            if client is self.client:  # else Seerr's settings changed meanwhile: these are the former one's
                self._announce(data["requests"])
            self._update_stamp()

    def _request_of(self, request_id: int) -> dict[str, Any] | None:
        return next((r for r in self.data.get("requests") or [] if r.get("id") == request_id), None)

    def _forget_media(self, req: dict[str, Any] | None) -> None:
        if self.client is None or not req:
            return
        media_type, tmdb_id = req.get("type"), req.get("tmdb_id")
        if media_type in MEDIA_TYPES and tmdb_id is not None:
            self.client.forget(media_type, int(tmdb_id))
        self.client.forget_quota(req.get("user_id"))

    def _forget_changed(self, before: list[dict[str, Any]], after: list[dict[str, Any]]) -> None:
        old = {r.get("id"): r for r in before if r.get("id") is not None}
        new = {r.get("id"): r for r in after if r.get("id") is not None}
        for rid, req in new.items():
            prev = old.get(rid)
            if prev is None or prev.get("status") != req.get("status"):
                self._forget_media(req)
        for rid, prev in old.items():
            if rid not in new:
                self._forget_media(prev)

    def _announce(self, requests: list[dict[str, Any]]) -> None:
        """Fire the events of what changed since the last read, and tell the people who asked."""
        if self.client is None or not self.seerr.get("ok"):
            return  # no Seerr, or unreachable (the old list was kept): nothing to compare
        if self._previous is not None:
            self._forget_changed(self._previous, requests)
        found = announce.changes(self._previous, requests)
        self._previous = list(requests)
        tell = bool(self.options.get(CONF_NOTIFY, DEFAULT_NOTIFY))
        for event, req in found:
            self.hass.bus.async_fire(event, announce.event_data(req))
            if tell and event in announce.NOTIFIED:
                people = announce.people_of(self.hass, self.ha_users_of(req.get("user_id")))
                self.hass.async_create_task(announce.notify(self.hass, people, event, req))

    def ha_users_of(self, seerr_id: Any) -> list[str]:
        """The Home Assistant users linked to a Seerr account (not through "everyone else")."""
        users = self.options.get(CONF_USERS) or {}
        return [ha for ha, sid in users.items() if ha != OTHERS and sid not in (None, "") and str(sid) == str(seerr_id)]

    async def _issues(self) -> list[dict[str, Any]]:
        if self.client is None:
            return []
        if not self.seerr.get("ok"):
            return self.data.get("issues", [])
        try:
            return await self.client.issues(self.hass.config.language)
        except SeerrError as err:
            _LOGGER.debug("Seerr issues: %s", err)
            return self.data.get("issues", [])

    async def _requests(self) -> tuple[list[dict[str, Any]], dict[str, int]]:
        if self.client is None:
            ir.async_delete_issue(self.hass, DOMAIN, REPAIR_SEERR_AUTH)
            return [], {}
        try:
            items, counts = await asyncio.gather(
                self.client.requests(self.hass.config.language), self.client.request_count()
            )
            if not self.seerr.get("version"):
                status = await self.client.status()
                self.seerr["version"] = status.get("version")
            self.seerr.update({"ok": True, "error": None})
            ir.async_delete_issue(self.hass, DOMAIN, REPAIR_SEERR_AUTH)
            return items, counts
        except SeerrAuthError:
            self.seerr.update({"ok": False, "error": "invalid_auth"})
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                REPAIR_SEERR_AUTH,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key=REPAIR_SEERR_AUTH,
            )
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

    @property
    def open_issues(self) -> int:
        return sum(i.get("status") == "open" for i in self.data.get("issues") or [])

    @property
    def problem_services(self) -> list[str]:
        bad = [
            str(s.get("name") or s.get("domain"))
            for s in self.data.get("services") or []
            if s.get("state") == "error" or s.get("retrying")
        ]
        if self.seerr.get("configured") and self.seerr.get("ok") is False:
            bad.append("Seerr")
        return bad

    @property
    def disk_alert(self) -> float:
        try:
            return max(0.0, float(self.options.get(CONF_DISK_ALERT, DEFAULT_DISK_ALERT) or 0))
        except (TypeError, ValueError):
            return 0.0

    def low_disks(self) -> list[dict[str, Any]]:
        """The folders whose free space is under the alert threshold (none when the alert is off)."""
        limit = self.disk_alert
        if not limit:
            return []
        out = []
        for disk in self.data.get("disks") or []:
            factor = _GB.get(str(disk.get("unit") or "GB").upper().replace(" ", ""))
            if factor is not None and float(disk.get("free") or 0) * factor < limit:
                out.append(disk)
        return out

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
            "phone_header": opts.get(CONF_PHONE_HEADER, "normal"),
            "counts": {"streams": self.streaming, "pending": self.pending, "downloads": self.downloading},
            **self.data,
        }
        # The download clients' history: for the administrators only (the jobs' names, read with the clients' keys).
        if not admin:
            out["history"] = _no_history()
            # Nor a request's server, profile and folder, nor the integrations' titles (some hold the app's address).
            out["requests"] = [
                {k: v for k, v in r.items() if k not in ADMIN_REQUEST_KEYS} for r in out.get("requests") or []
            ]
            out["services"] = [{k: v for k, v in s.items() if k != "title"} for s in out.get("services") or []]
        out["low_disks"] = [d.get("path") for d in self.low_disks()]
        out["age_limit"] = self.limit_for(user_id, admin)
        if admin:
            out["options"] = {
                CONF_REQUESTS: opts.get(CONF_REQUESTS, REQUESTS_EVERYONE),
                CONF_UPCOMING_DAYS: self.days,
                CONF_USERS: dict(opts.get(CONF_USERS) or {}),
                CONF_LIMITS: dict(opts.get(CONF_LIMITS) or {}),
                CONF_NOTIFY: bool(opts.get(CONF_NOTIFY, DEFAULT_NOTIFY)),
                CONF_DISK_ALERT: self.disk_alert,
                CONF_PHONE_HEADER: opts.get(CONF_PHONE_HEADER, "normal"),
            }
            out["webhook"] = self.webhook_url
        return out

    async def async_state(self, *, admin: bool, user_id: str | None = None) -> dict[str, Any]:
        """The panel's state; for someone with an age limit, without the requests and problems beyond it (the other
        people's requests would show their posters), nor what can't be rated: what is playing, coming or downloading."""
        out = self.state(admin=admin, user_id=user_id)
        limit = out["age_limit"]
        if limit is None:
            return out
        # What the players, the *arr apps and the download clients name can't be rated (no TMDB id): left out.
        out["streams"] = {"sessions": [], "tautulli": None, "users": []}
        out["counts"] = {**out["counts"], "streams": 0}
        out["upcoming"] = []
        out["downloads"] = {**(out.get("downloads") or {}), "items": []}
        if self.client is None:
            return out
        for key, kind, ident in (("requests", "type", "tmdb_id"), ("issues", "media_type", "tmdb_id")):
            items = out.get(key) or []
            keys = [{"type": i.get(kind), "id": i.get(ident)} for i in items]
            kept = {id(k) for k in await self._filter(keys, limit, self.hass.config.language)}
            out[key] = [i for i, k in zip(items, keys, strict=True) if id(k) in kept]
        return out

    # The webhook Seerr posts to (set by __init__ once registered).
    webhook_url: str | None = None

    # ── Parental control ──

    def limit_for(self, user_id: str | None, admin: bool) -> int | None:
        """The highest age rating shown to a user: none for administrators, else their line in the settings."""
        if admin:
            return None
        value = (self.options.get(CONF_LIMITS) or {}).get(user_id or "")
        try:
            return int(value) if value not in (None, "") else None
        except (TypeError, ValueError):
            return None

    @property
    def region(self) -> str:
        return str(getattr(self.hass.config, "country", None) or "US").upper()

    async def _rated(self, item: dict[str, Any], language: str | None) -> dict[str, Any] | None:
        async with self._ratings:
            try:
                return await self._seerr().details(item["type"], item["id"], language)
            except (SeerrError, KeyError, TypeError):
                return None

    async def _filter(self, items: list[dict[str, Any]], limit: int | None, language: str | None) -> list[dict]:
        """The titles someone limited to `limit` may see (each one's rating from its details, cached)."""
        if limit is None or not items:
            return items
        details = await asyncio.gather(*(self._rated(i, language) for i in items))
        return [
            item
            for item, info in zip(items, details, strict=True)
            if info is not None
            and allowed(age_for(info.get("certifications") or {}, self.region), bool(info.get("adult")), limit)
        ]

    def _seerr(self) -> SeerrClient:
        if self.client is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_seerr")
        return self.client

    async def home(self, language: str | None, limit: int | None = None) -> dict[str, Any]:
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
        if limit is not None:
            filtered = await asyncio.gather(*(self._filter(rows[n], limit, language) for n in names))
            rows = dict(zip(names, filtered, strict=True))
        return rows

    async def search(self, query: str, language: str | None, limit: int | None = None) -> dict[str, Any]:
        """The titles found (`results`) and the people (`people`)."""
        try:
            titles, people = await self._seerr().search(query, language)
            results = await self._filter(titles, limit, language)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        if limit is not None:
            # The titles a person is known for are not rated: not named to someone limited.
            people = [{**p, "known_for": []} for p in people]
        return {"results": results, "people": people}

    async def details(
        self, media_type: str, tmdb_id: int, language: str | None, limit: int | None = None
    ) -> dict[str, Any]:
        """A title's page, with its minimum age and whether it is beyond the user's limit."""
        if media_type not in MEDIA_TYPES:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="bad_media_type")
        try:
            info = await self._seerr().details(media_type, tmdb_id, language)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        age = age_for(info.get("certifications") or {}, self.region)
        blocked = not allowed(age, bool(info.get("adult")), limit)
        if blocked:
            return {
                **info,
                "age": age,
                "blocked": True,
                "title": "",
                "year": None,
                "rating": None,
                "runtime": None,
                "genres": [],
                "seasons": [],
                "certifications": {},
                "requested": [],
                "media_id": None,
                "poster": None,
                "backdrop": None,
                "overview": "",
                "tagline": "",
                "makers": [],
                "cast": [],
                "trailer": None,
                "media_url": None,
                "play_ids": {},
                "collection": None,
            }
        return {**info, "age": age, "blocked": False}

    async def related(self, media_type: str, tmdb_id: int, language: str | None, limit: int | None = None) -> list:
        if media_type not in MEDIA_TYPES:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="bad_media_type")
        return await self._filter(await self._seerr().related(media_type, tmdb_id, language), limit, language)

    async def collection(self, collection_id: int, language: str | None, limit: int | None = None) -> dict[str, Any]:
        try:
            info = await self._seerr().collection(collection_id, language)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        return {**info, "parts": await self._filter(info["parts"], limit, language)}

    async def person(self, person_id: int, language: str | None, limit: int | None = None) -> dict[str, Any]:
        try:
            info = await self._seerr().person(person_id, language)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        return {**info, "titles": await self._filter(info["titles"], limit, language)}

    async def filters(self, media_type: str, language: str | None) -> dict[str, Any]:
        """The genres and the streaming platforms (of the home country) to browse by."""
        client = self._seerr()
        genres, providers = await asyncio.gather(
            client.genres(media_type, language), client.providers(media_type, self.region), return_exceptions=True
        )
        return {
            "genres": [] if isinstance(genres, BaseException) else genres,
            "providers": [] if isinstance(providers, BaseException) else providers,
            "region": self.region,
        }

    async def browse(
        self,
        media_type: str,
        *,
        ranking: str = "popular",
        genre: int | None,
        provider: int | None,
        decade: int | None = None,
        min_rating: int | None = None,
        page: int,
        language: str | None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """A page of Seerr's discover list, ranked, of a genre and/or a platform, or a daily/weekly trend."""
        params: dict[str, Any] = {"page": page}
        trending = ranking in BROWSE_TRENDING
        if trending:
            # Seerr's trends take no genre nor platform.
            path = "/discover/trending"
            params.update(mediaType=media_type, timeWindow=ranking)
        else:
            movie = media_type == "movie"
            path = "/discover/movies" if movie else "/discover/tv"
            if genre:
                params["genre"] = genre
            if provider:
                params.update({"watchProviders": provider, "watchRegion": self.region})
            params.update(self._ranking(ranking, movie))
            if min_rating and ranking != "upcoming":  # nobody has voted yet for a title not out
                params["voteAverageGte"] = min_rating
                params.setdefault("voteCountGte", BROWSE_RATING_VOTES)
            if decade and ranking not in ("recent", "upcoming"):
                field = "primaryReleaseDate" if movie else "firstAirDate"
                if decade > 1970:
                    params[f"{field}Gte"] = f"{decade}-01-01"
                if decade < 2020:
                    params[f"{field}Lte"] = f"{decade + 9}-12-31"
        try:
            found, pages = await self._seerr().lists_page(path, params, media_type, language)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        if trending:
            # An older Seerr ignores mediaType and mixes films and series.
            found = [i for i in found if i["type"] == media_type]
        return {"results": await self._filter(found, limit, language), "more": page < min(pages, BROWSE_MAX_PAGE)}

    @staticmethod
    def _ranking(ranking: str, movie: bool) -> dict[str, Any]:
        """Seerr's sort and bounds of a ranking (the titles nobody voted for left out of the dated ones)."""
        if ranking == "rated":
            return {"sortBy": "vote_average.desc", "voteCountGte": BROWSE_RATED_VOTES}
        if ranking not in ("recent", "upcoming"):
            return {"sortBy": "popularity.desc"}
        today = dt_util.now().date()
        field = "primaryReleaseDate" if movie else "firstAirDate"
        if ranking == "recent":
            return {
                f"{field}Gte": (today - timedelta(days=BROWSE_WINDOW_DAYS)).isoformat(),
                f"{field}Lte": today.isoformat(),
                "sortBy": ("primary_release_date" if movie else "first_air_date") + ".desc",
                "voteCountGte": BROWSE_RECENT_VOTES,
            }
        # Coming soon: the most awaited first (nobody has voted yet for a title not out).
        return {
            f"{field}Gte": (today + timedelta(days=1)).isoformat(),
            f"{field}Lte": (today + timedelta(days=BROWSE_WINDOW_DAYS)).isoformat(),
            "sortBy": "popularity.desc",
        }

    async def me(self, user_id: str | None) -> dict[str, Any]:
        """The user's Seerr account and its request quota."""
        seerr_id = self.seerr_user(user_id)
        quota = None
        if seerr_id is not None and self.client is not None:
            try:
                quota = await self.client.quota(seerr_id)
            except SeerrError:
                quota = None
        return {"seerr_id": seerr_id, "quota": quota}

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
        as_user = None
        if seerr_user is not None and admin:
            body["userId"] = seerr_user
        elif seerr_user is not None:
            # As that account, not only for it: Seerr approves at once what its administrator (the API key's account)
            # asks for someone else.
            as_user = seerr_user
        elif not admin:
            # Never as the API key's account (Seerr's administrator: auto-approved) for someone who is not an
            # administrator in Home Assistant.
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_seerr_account")
        try:
            result = await self._seerr().create_request(body, as_user)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        self._seerr().forget_quota(seerr_user)
        self.hass.async_create_task(self.async_refresh())
        return result

    async def manage(self, request_id: int, action: str, body: dict[str, Any] | None = None) -> None:
        """An administrator's change to a request: retry a failed one, delete it, or change its seasons, server,
        quality profile or root folder."""
        client = self._seerr()
        try:
            if action == "retry":
                await client.retry(request_id)
            elif action == "delete":
                await client.delete_request(request_id)
            else:
                await client.update_request(request_id, body or {})
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        req = self._request_of(request_id)
        await self.async_refresh()
        self._forget_media(req)

    async def report(
        self,
        media_type: str,
        tmdb_id: int,
        *,
        kind: str,
        message: str,
        reporter: str | None,
        limited_id: str | None = None,
        season: int | None = None,
        episode: int | None = None,
    ) -> dict[str, Any]:
        """Report a problem with a title (Seerr issue). Made with the API key: the reporter's name is added.
        `limited_id`: the user the number of reports is limited for (None: an administrator)."""
        if limited_id is not None:
            now = time.monotonic()
            recent = [at for at in self._reports.get(limited_id, []) if now - at < REPORTS_WINDOW]
            if len(recent) >= REPORTS_MAX:
                raise ServiceValidationError(translation_domain=DOMAIN, translation_key="too_many_reports")
            self._reports[limited_id] = [*recent, now]
        info = await self.details(media_type, tmdb_id, self.hass.config.language)
        if not info.get("media_id"):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_in_library")
        text = message.strip()
        if reporter:
            text = f"{text}\n\n— {reporter} ({TITLE_SUFFIX})"
        body: dict[str, Any] = {"issueType": ISSUE_KINDS[kind], "message": text, "mediaId": info["media_id"]}
        if media_type == "tv":
            body.update({"problemSeason": int(season or 0), "problemEpisode": int(episode or 0)})
        try:
            result = await self._seerr().create_issue(body)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_refresh()
        return result

    async def issue_status(self, issue_id: int, resolved: bool) -> None:
        try:
            await self._seerr().issue_status(issue_id, resolved)
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_refresh()

    async def torrent(self, entry_id: str, torrent_id: int, start: bool) -> None:
        """Pause or resume a Transmission transfer (the only download client whose transfers Home Assistant drives)."""
        service = "start_torrent" if start else "stop_torrent"
        if not self.hass.services.has_service("transmission", service):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_torrent_control")
        await self.hass.services.async_call(
            "transmission", service, {"entry_id": entry_id, "id": int(torrent_id)}, blocking=True
        )
        await self.async_refresh()

    async def downloader_control(self, entity_id: str) -> None:
        """Press SABnzbd's pause or resume button, or toggle a torrent client's alternative speed limit."""
        entry = er.async_get(self.hass).async_get(entity_id)
        kind = collect.downloader_control(entry)
        if entry is None or kind is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_torrent_control")
        call = self.hass.services.async_call
        if kind == "speed_limit":
            await call("switch", "toggle", {"entity_id": entry.entity_id}, blocking=True)
        else:
            await call("button", "press", {"entity_id": entry.entity_id}, blocking=True)
            # SABnzbd's own read comes later: ask for it now, so that the panel shows the new state.
            status = collect.sabnzbd_status(self.hass, entry.config_entry_id)
            if status is not None and self.hass.services.has_service("homeassistant", "update_entity"):
                await call("homeassistant", "update_entity", {"entity_id": status.entity_id}, blocking=True)
        await self.async_refresh()

    async def moderate(self, request_id: int, approve: bool) -> None:
        client = self._seerr()
        try:
            await (client.approve(request_id) if approve else client.decline(request_id))
        except SeerrError as err:
            raise HomeAssistantError(str(err)) from err
        req = self._request_of(request_id)
        await self.async_refresh()
        self._forget_media(req)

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
        if CONF_LIMITS in changes:
            options[CONF_LIMITS] = {str(k): int(v) for k, v in changes[CONF_LIMITS].items() if v not in (None, "")}
        if CONF_NOTIFY in changes:
            options[CONF_NOTIFY] = bool(changes[CONF_NOTIFY])
        if CONF_PHONE_HEADER in changes:
            options[CONF_PHONE_HEADER] = changes[CONF_PHONE_HEADER]
        if CONF_DISK_ALERT in changes:
            options[CONF_DISK_ALERT] = float(changes[CONF_DISK_ALERT] or 0)
        self.hass.config_entries.async_update_entry(self.entry, options=options)
