"""What the media server is doing, read from the integrations already in Home Assistant.

Nothing here talks to a server: the sessions' media players (Jellyfin, Plex, Emby, Music Assistant), Tautulli's sensors,
the *arr apps' sensors and actions (Sonarr, Radarr, Lidarr), the download clients' sensors and actions (qBittorrent,
Transmission, SABnzbd…), their calendars, and the config entries of all of them (is each one connected?). Each reader
is on its own: one integration missing or failing never empties the others.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.media_player import MediaPlayerEntityFeature
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import ARR_APPS, DOWNLOADERS, NAMES, PLAYERS, STATS_APPS, WATCHED

_LOGGER = logging.getLogger(__name__)

_BAD = (STATE_UNAVAILABLE, STATE_UNKNOWN, "", None)
_PERCENT = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*%?\s*$")
# Sonarr's and Lidarr's disk space attributes: "123.45/931.51GB (13.25%)".
_DISK = re.compile(r"^\s*([\d.]+)\s*/\s*([\d.]+)\s*([KMGTP]i?B)", re.IGNORECASE)
_SXXEXX = re.compile(r"S(\d{1,3})E(\d{1,4})", re.IGNORECASE)
_SONARR_ACTION_DAYS = 30
_HHMMSS = re.compile(r"^\s*(\d+):(\d{2}):(\d{2})\s*$")
# qBittorrent's "unknown" time left: 8 640 000 s (100 days), shown by Home Assistant as 2400:00:00.
_ETA_UNKNOWN = 8_640_000
_TITLE_KEYS = ("series_title", "title", "series", "show", "movie_title", "album_title", "name")
_DATE_KEYS = (
    "air_date_utc",
    "airDateUtc",
    "air_date",
    "airDate",
    "release_date",
    "digital_release",
    "physical_release",
    "in_cinemas",
    "inCinemas",
    "digitalRelease",
    "physicalRelease",
    "releaseDate",
    "start",
)


def _num(state: State | None) -> float | None:
    if state is None or state.state in _BAD:
        return None
    try:
        return float(state.state)
    except (TypeError, ValueError):
        return None


def _percent(value: Any) -> float | None:
    if isinstance(value, int | float):
        return max(0.0, min(100.0, float(value)))
    m = _PERCENT.match(str(value or ""))
    return max(0.0, min(100.0, float(m.group(1)))) if m else None


def _entities(hass: HomeAssistant, platforms: tuple[str, ...], domain: str | None = None) -> list[er.RegistryEntry]:
    reg = er.async_get(hass)
    return [
        e
        for e in reg.entities.values()
        if e.platform in platforms and (domain is None or e.domain == domain) and not e.disabled_by
    ]


def _eta(value: Any) -> str | None:
    """A time left as the app gives it, or None when it is unknown (None, "None", qBittorrent's 100 days)."""
    if value in (None, "", "None", "none", "∞"):
        return None
    if isinstance(value, int | float):
        return (
            None
            if value <= 0 or value >= _ETA_UNKNOWN
            else f"{int(value) // 3600:02d}:{int(value) % 3600 // 60:02d}:{int(value) % 60:02d}"
        )
    m = _HHMMSS.match(str(value))
    if m and int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) >= _ETA_UNKNOWN:
        return None
    return str(value)


def _key(entry: er.RegistryEntry) -> str:
    return f"{entry.translation_key or ''} {entry.unique_id or ''} {entry.entity_id}".lower()


# ── Streams ────────────────────────────────────────────────────────────────────


def _session(state: State, platform: str) -> dict[str, Any]:
    a = state.attributes
    series = a.get("media_series_title")
    duration = a.get("media_duration")
    position = a.get("media_position")
    if position is not None and state.state == "playing" and (at := a.get("media_position_updated_at")):
        # The position as of now (it was read at media_position_updated_at).
        stamp = at if not isinstance(at, str) else dt_util.parse_datetime(at)
        if stamp is not None:
            position = float(position) + max(0.0, (dt_util.utcnow() - stamp).total_seconds())
    features = int(a.get("supported_features") or 0)
    progress = None
    remaining = None
    if isinstance(duration, int | float) and duration > 0 and isinstance(position, int | float):
        progress = round(min(100.0, max(0.0, position / duration * 100)), 1)
        remaining = max(0, round((duration - position) / 60))
    season, episode = a.get("media_season"), a.get("media_episode")
    return {
        "player": state.entity_id,
        "app": platform,
        "title": series or a.get("media_title") or a.get("media_album_name") or "",
        "episode": a.get("media_title") if series and a.get("media_title") != series else "",
        "artist": "" if series else (a.get("media_artist") or ""),
        "album": "" if series else (a.get("media_album_name") or ""),
        "season": season,
        "number": episode,
        "type": a.get("media_content_type") or "",
        "device": a.get("friendly_name") or state.entity_id,
        "paused": state.state == "paused",
        "progress": progress,
        "remaining": remaining,
        "picture": a.get("entity_picture"),
        "controls": bool(features & int(MediaPlayerEntityFeature.PAUSE)),
        "can_stop": bool(features & int(MediaPlayerEntityFeature.STOP)),
        "can_next": bool(features & int(MediaPlayerEntityFeature.NEXT_TRACK)),
    }


def _tautulli(hass: HomeAssistant) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Tautulli's totals (streams, direct play / stream / transcode, bandwidth) and its per-user sessions."""
    totals: dict[str, Any] = {}
    users: dict[str, dict[str, Any]] = {}
    roles = {
        "watching_count": "count",
        "stream_count_direct_play": "direct_play",
        "stream_count_direct_stream": "direct_stream",
        "stream_count_transcode": "transcode",
        "total_bandwidth": "bandwidth",
        "lan_bandwidth": "lan",
        "wan_bandwidth": "wan",
    }
    per_user = {
        "state": "state",
        "full_title": "title",
        "progress": "progress",
        "transcode_decision": "decision",
        "stream_resolution": "resolution",
    }
    for entry in _entities(hass, STATS_APPS, "sensor"):
        state = hass.states.get(entry.entity_id)
        if state is None:
            continue
        key = entry.translation_key or ""
        if key in roles:
            value = _num(state)
            if value is not None:
                totals[roles[key]] = value
                if key.endswith("bandwidth"):
                    totals[f"{roles[key]}_unit"] = state.attributes.get("unit_of_measurement") or ""
        elif key in per_user and entry.device_id:
            user = users.setdefault(entry.device_id, {"device_id": entry.device_id})
            user[per_user[key]] = state.state
    sessions = []
    names = {}
    if users:
        from homeassistant.helpers import device_registry as dr

        dev = dr.async_get(hass)
        names = {d: (dev.async_get(d).name if dev.async_get(d) else "") for d in users}
    for device_id, u in users.items():
        if str(u.get("state", "")).lower() not in ("playing", "paused", "buffering"):
            continue
        sessions.append(
            {
                "user": names.get(device_id) or "",
                "title": u.get("title") or "",
                "paused": str(u.get("state")).lower() == "paused",
                "progress": _percent(u.get("progress")),
                "decision": str(u.get("decision") or "").lower().replace(" ", "_"),
                "resolution": u.get("resolution") or "",
            }
        )
    return (totals or None), sessions


_PLAY_ID = {"plex": "plex", "jellyfin": "jellyfin", "emby": "jellyfin", "embymedia": "jellyfin"}


def players(hass: HomeAssistant, ids: dict[str, str]) -> list[dict[str, str]]:
    """Online players supporting direct playback for one of this title's server IDs."""
    found = []
    for entry in _entities(hass, tuple(_PLAY_ID), "media_player"):
        state = hass.states.get(entry.entity_id)
        if state is None or state.state not in ("idle", "playing", "paused", "on", "buffering"):
            continue
        if not (state.attributes.get("supported_features", 0) & MediaPlayerEntityFeature.PLAY_MEDIA):
            continue
        if _PLAY_ID[entry.platform] in ids:
            found.append(
                {"entity_id": entry.entity_id, "name": state.name, "platform": entry.platform, "state": state.state}
            )
    return found


def streams(hass: HomeAssistant) -> dict[str, Any]:
    out = []
    for entry in _entities(hass, PLAYERS, "media_player"):
        state = hass.states.get(entry.entity_id)
        if state is None or state.state not in ("playing", "paused"):
            continue
        if not (
            state.attributes.get("media_title")
            or state.attributes.get("media_series_title")
            or state.attributes.get("media_album_name")
        ):
            continue
        out.append(_session(state, entry.platform))
    totals, users = _tautulli(hass)
    out.sort(key=lambda s: (s["paused"], s["title"]))
    return {"sessions": out, "tautulli": totals, "users": users}


# ── Lists from the integrations' actions (and their sensors' attributes) ───────


def items_of(resp: Any, kind: str, app: str) -> list[dict[str, Any]]:
    """The items of an action's response, whatever its shape: a list of records, or records keyed by their title,
    possibly one level down ({"shows": {…}}, {"torrents": {…}}). A record is kept when it has a title."""
    out: list[dict[str, Any]] = []

    def pick(o: dict[str, Any], keys: tuple[str, ...]) -> Any:
        return next((o[k] for k in keys if o.get(k) not in (None, "")), None)

    def record(o: Any, key: str | None = None) -> bool:
        if not isinstance(o, dict) or not o:
            return False
        if all(isinstance(v, dict | list) for v in o.values()):
            return False  # a container ({"shows": {…}}): walked into, never a record itself
        title = pick(o, _TITLE_KEYS)
        if isinstance(o.get("series"), dict):
            title = o["series"].get("title") or title
        if isinstance(o.get("movie"), dict):
            title = o["movie"].get("title") or title
        title = title if isinstance(title, str) and title else key
        if not isinstance(title, str) or not title:
            return False
        season = o.get("season_number", o.get("seasonNumber", o.get("season")))
        number = o.get("episode_number", o.get("episodeNumber", o.get("episode")))
        size = o.get("size")
        left = o.get("sizeleft", o.get("size_left"))
        progress = _percent(o.get("progress", o.get("percent_done", o.get("percent", o.get("percentage")))))
        if progress is None and isinstance(size, int | float) and size > 0 and isinstance(left, int | float):
            progress = round((size - left) / size * 100, 1)
        date = pick(o, _DATE_KEYS)
        when = dt_util.parse_datetime(date) if isinstance(date, str) else None
        if when is None and isinstance(date, str) and len(date) == 10:
            parsed = dt_util.parse_date(date)
            when = dt_util.start_of_local_day(parsed) if parsed else None
        episode_title = o.get("episode_title") or (o.get("title") if o.get("series_title") else "")
        out.append(
            {
                "app": app,
                "kind": kind,
                "title": title,
                "episode": episode_title if isinstance(episode_title, str) else "",
                "season": season if isinstance(season, int) else None,
                "number": number if isinstance(number, int) else None,
                "date": when.isoformat() if when else None,
                "progress": progress,
                "status": str(o.get("status") or o.get("state") or "").lower(),
                "eta": _eta(o.get("eta", o.get("timeleft", o.get("time_left")))),
                "id": o.get("id") if isinstance(o.get("id"), int | str) else None,
            }
        )
        return True

    def walk(v: Any, depth: int, key: str | None = None) -> None:
        if depth > 4 or not isinstance(v, dict | list):
            return
        if isinstance(v, list):
            for x in v:
                if not record(x):
                    walk(x, depth + 1)
            return
        if key is not None and record(v, key):
            return
        for k, x in v.items():
            if isinstance(x, dict | list):
                walk(x, depth + 1, k)

    walk(resp, 0)
    return out


async def _action(hass: HomeAssistant, domain: str, service: str, data: dict[str, Any]) -> Any:
    try:
        return await hass.services.async_call(domain, service, data, blocking=True, return_response=True)
    except Exception as err:  # noqa: BLE001 - one integration failing never empties the others
        _LOGGER.debug("%s.%s failed: %s", domain, service, err)
        return None


def _loaded(hass: HomeAssistant, domain: str) -> list[str]:
    return [e.entry_id for e in hass.config_entries.async_entries(domain) if e.state is ConfigEntryState.LOADED]


def _from_attributes(hass: HomeAssistant, apps: tuple[str, ...], pattern: re.Pattern[str], kind: str) -> list[dict]:
    """The items an *arr sensor lists in its attributes: {"Show S01E02": "45.00%"} (queue), {"Show": "S01E02"}."""
    out = []
    skip = {"unit_of_measurement", "friendly_name", "icon", "device_class", "state_class", "attribution"}
    for entry in _entities(hass, apps, "sensor"):
        if not pattern.search(_key(entry)):
            continue
        state = hass.states.get(entry.entity_id)
        if state is None:
            continue
        for name, value in state.attributes.items():
            if name in skip or not isinstance(value, str | int | float):
                continue
            text = f"{name} {value}"
            ep = _SXXEXX.search(text)
            title = _SXXEXX.sub("", name).strip() or name
            out.append(
                {
                    "app": entry.platform,
                    "kind": kind,
                    "title": title,
                    "episode": "",
                    "season": int(ep.group(1)) if ep else None,
                    "number": int(ep.group(2)) if ep else None,
                    "date": None,
                    "progress": _percent(value) if kind == "queue" else None,
                    "status": "" if _percent(value) is not None or ep else str(value).lower(),
                    "eta": None,
                }
            )
    return out


def _calendar_item(app: str, event: dict[str, Any], start: datetime, end: datetime) -> dict[str, Any] | None:
    """Some calendars return additional release dates outside the requested window."""
    raw = event.get("start")
    if not isinstance(raw, str):
        return None
    if len(raw) == 10:
        day = dt_util.parse_date(raw)
        if not day or not start.date() <= day < end.date():
            return None
    else:
        when = dt_util.parse_datetime(raw)
        if not when or not start <= dt_util.as_local(when) < end:
            return None
    title = event.get("summary") or ""
    episode = ""
    season = number = None
    if app == "sonarr" and (match := _SXXEXX.search(title)):
        season, number = map(int, match.groups())
        episode = title[match.end() :].lstrip(" -·")
        title = title[: match.start()].rstrip(" -·") or title
    return {
        "app": app,
        "kind": "upcoming",
        "title": title,
        "episode": episode,
        "season": season,
        "number": number,
        "date": raw,
        "progress": None,
        "status": "",
        "eta": None,
    }


async def upcoming(hass: HomeAssistant, days: int) -> list[dict[str, Any]]:
    """The episodes, films and albums coming up in the next `days`: the apps' get_upcoming actions where Home
    Assistant has them, the calendars of those apps (Radarr's), else what the sensors list."""
    out: list[dict[str, Any]] = []
    done: set[str] = set()
    start = dt_util.start_of_local_day()
    end = start + timedelta(days=days)
    calendars = _entities(hass, ARR_APPS, "calendar")
    # Sonarr's action accepts at most 30 days and has no offset. For longer
    # windows prefer its calendar, falling back to the action on failure.
    covered: set[str] = set()
    long_window = days > _SONARR_ACTION_DAYS

    async def read_action(app: str, entry_id: str) -> None:
        data: dict[str, Any] = {"entry_id": entry_id}
        if app == "sonarr":
            data["days"] = min(days, _SONARR_ACTION_DAYS)
        resp = await _action(hass, app, "get_upcoming", data)
        if resp is not None:
            out.extend(items_of(resp, "upcoming", app))
            done.add(app)
            covered.add(entry_id)

    for app in ARR_APPS:
        if (app == "sonarr" and long_window) or not hass.services.has_service(app, "get_upcoming"):
            continue
        for entry_id in _loaded(hass, app):
            await read_action(app, entry_id)
    for entry in calendars:
        if entry.config_entry_id in covered:
            continue
        resp = await _action(
            hass,
            "calendar",
            "get_events",
            {"entity_id": entry.entity_id, "start_date_time": start, "end_date_time": end},
        )
        events = ((resp or {}).get(entry.entity_id) or {}).get("events")
        if not isinstance(events, list):
            continue
        out.extend(item for event in events if (item := _calendar_item(entry.platform, event, start, end)))
        done.add(entry.platform)
        if entry.config_entry_id:
            covered.add(entry.config_entry_id)
    if long_window and hass.services.has_service("sonarr", "get_upcoming"):
        for entry_id in _loaded(hass, "sonarr"):
            if entry_id not in covered:
                await read_action("sonarr", entry_id)
    rest = tuple(a for a in ARR_APPS if a not in done)
    if rest:
        out.extend(_from_attributes(hass, rest, re.compile(r"upcoming"), "upcoming"))
    # Dated first, by date; then the rest, by title.
    out.sort(key=lambda i: (i["date"] is None, i["date"] or "", i["title"]))
    return out


def downloader_control(entry: er.RegistryEntry | None) -> str | None:
    """What an entity does to its whole download client: "pause", "resume" or "speed_limit" (None: nothing here)."""
    if entry is None:
        return None
    if entry.platform == "sabnzbd" and entry.domain == "button" and entry.translation_key in ("pause", "resume"):
        return entry.translation_key
    if entry.platform in ("qbittorrent", "transmission") and entry.domain == "switch":
        return "speed_limit" if re.search(r"alternative_speed|turtle_mode", _key(entry)) else None
    return None


def sabnzbd_status(hass: HomeAssistant, config_entry_id: str | None) -> State | None:
    """The state of a SABnzbd's status sensor ("Paused", "Downloading"…)."""
    for entry in _entities(hass, ("sabnzbd",), "sensor"):
        if entry.config_entry_id == config_entry_id and entry.translation_key == "status":
            return hass.states.get(entry.entity_id)
    return None


def _download_controls(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The controls of a whole download client: SABnzbd's pause / resume buttons, the torrent clients' speed limit."""
    controls: list[dict[str, Any]] = []
    for entry in _entities(hass, ("sabnzbd", "qbittorrent", "transmission")):
        kind = downloader_control(entry)
        state = hass.states.get(entry.entity_id) if kind else None
        if kind is None or state is None or state.state == STATE_UNAVAILABLE:
            continue
        if kind == "speed_limit":
            if state.state not in _BAD:
                controls.append(
                    {"app": entry.platform, "kind": kind, "entity_id": entry.entity_id, "on": state.state == "on"}
                )
            continue
        # One button at a time: Resume while the client is paused, else Pause (a button never pressed is "unknown").
        status = sabnzbd_status(hass, entry.config_entry_id)
        paused = status is not None and status.state.lower() == "paused"
        if (kind == "resume") == paused:
            controls.append({"app": entry.platform, "kind": kind, "entity_id": entry.entity_id, "on": paused})
    return controls


async def downloads(hass: HomeAssistant) -> dict[str, Any]:
    """The download queue of the *arr apps and the active transfers of the download clients, with the speeds."""
    items: list[dict[str, Any]] = []
    done: set[str] = set()
    for app in ARR_APPS:
        if not hass.services.has_service(app, "get_queue"):
            continue
        for entry_id in _loaded(hass, app):
            resp = await _action(hass, app, "get_queue", {"entry_id": entry_id})
            if resp is not None:
                items.extend(items_of(resp, "queue", app))
                done.add(app)
    rest = tuple(a for a in ARR_APPS if a not in done)
    if rest:
        items.extend(_from_attributes(hass, rest, re.compile(r"queue"), "queue"))
    if hass.services.has_service("qbittorrent", "get_all_torrents"):
        resp = await _action(hass, "qbittorrent", "get_all_torrents", {"torrent_filter": "active"})
        items.extend(items_of(resp, "torrent", "qbittorrent") if resp else [])
    if hass.services.has_service("transmission", "get_torrents"):
        for entry_id in _loaded(hass, "transmission"):
            resp = await _action(hass, "transmission", "get_torrents", {"entry_id": entry_id, "torrent_filter": "all"})
            # Paused ones too (they can be resumed from the panel), not the finished ones.
            found = [i for i in items_of(resp, "torrent", "transmission") if (i["progress"] or 0) < 100] if resp else []
            for item in found:
                item["entry_id"] = entry_id
                item["paused"] = item["status"] in ("stopped", "paused")
            items.extend(found)
    speeds = []
    queued = []
    for entry in _entities(hass, DOWNLOADERS, "sensor"):
        key = entry.translation_key or ""
        state = hass.states.get(entry.entity_id)
        value = _num(state)
        if value is None or state is None:
            continue
        unit = state.attributes.get("unit_of_measurement") or ""
        if key in ("download_speed", "speed"):
            speeds.append({"app": entry.platform, "value": value, "unit": unit})
        elif key in ("queue_count", "active_torrents"):
            queued.append({"app": entry.platform, "count": int(value)})
    # The furthest first, then the ones without a progress.
    items.sort(key=lambda i: (i["progress"] is None, -(i["progress"] or 0), i["title"]))
    return {"items": items, "speeds": speeds, "counts": queued, "controls": _download_controls(hass)}


# ── Server: disks, libraries, services ─────────────────────────────────────────


def disks(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Free and total space of the folders the apps store into (one line per path, the same path counted once)."""
    seen: dict[str, dict[str, Any]] = {}
    for entry in _entities(hass, (*ARR_APPS, *DOWNLOADERS), "sensor"):
        key = _key(entry)
        state = hass.states.get(entry.entity_id)
        if state is None or not re.search(r"disk_?space", key):
            continue
        found = False
        for path, value in state.attributes.items():
            m = _DISK.match(str(value)) if isinstance(value, str) else None
            if m:
                found = True
                seen.setdefault(
                    path,
                    {
                        "path": path,
                        "free": float(m.group(1)),
                        "total": float(m.group(2)),
                        "unit": m.group(3),
                        "app": entry.platform,
                    },
                )
        value = _num(state)
        if not found and value is not None:
            name = state.attributes.get("friendly_name") or entry.entity_id
            seen.setdefault(
                name,
                {
                    "path": name,
                    "free": value,
                    "total": None,
                    "unit": state.attributes.get("unit_of_measurement") or "",
                    "app": entry.platform,
                },
            )
    return sorted(seen.values(), key=lambda d: d["path"])


_LIBRARY = {"radarr": "movies", "sonarr": "series", "lidarr": "albums"}


def libraries(hass: HomeAssistant) -> list[dict[str, Any]]:
    """The libraries' counts: films (Radarr), series (Sonarr), albums (Lidarr) and Plex's libraries."""
    out = []
    for entry in _entities(hass, (*ARR_APPS, "plex"), "sensor"):
        state = hass.states.get(entry.entity_id)
        value = _num(state)
        if value is None or state is None:
            continue
        if entry.platform in _LIBRARY and entry.translation_key == _LIBRARY[entry.platform]:
            out.append({"app": entry.platform, "kind": _LIBRARY[entry.platform], "name": "", "count": int(value)})
        elif entry.platform == "plex" and "library" in _key(entry):
            out.append(
                {
                    "app": "plex",
                    "kind": str(state.attributes.get("library_type") or "library"),
                    "name": state.attributes.get("friendly_name") or "",
                    "count": int(value),
                }
            )
    return out


def services(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Each media integration set up in Home Assistant, and whether it is connected."""
    out = []
    for domain in WATCHED:
        for entry in hass.config_entries.async_entries(domain):
            if entry.disabled_by:
                continue
            state = entry.state
            out.append(
                {
                    "domain": domain,
                    "name": NAMES.get(domain, domain),
                    "title": entry.title,
                    "state": _SERVICE_STATE.get(state, "error"),
                    # Home Assistant keeps trying to reach it: a problem, unlike an entry still starting.
                    **({"retrying": True} if state is ConfigEntryState.SETUP_RETRY else {}),
                }
            )
    return out


# A config entry's state, as the Server tab shows it: still starting or retrying is not "not working".
_SERVICE_STATE = {
    ConfigEntryState.LOADED: "ok",
    ConfigEntryState.SETUP_RETRY: "retry",
    ConfigEntryState.SETUP_IN_PROGRESS: "retry",
    ConfigEntryState.NOT_LOADED: "retry",
}


def found(hass: HomeAssistant) -> list[str]:
    """The media integrations with at least one loaded config entry."""
    return [d for d in WATCHED if _loaded(hass, d)]
