"""Reading the server's state from the integrations in Home Assistant (no server talked to)."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.media_hub import collect


def _entity(hass: HomeAssistant, platform: str, entity_id: str, state: str, attrs=None, key=None, device_id=None):
    reg = er.async_get(hass)
    domain, object_id = entity_id.split(".")
    reg.async_get_or_create(
        domain, platform, object_id, suggested_object_id=object_id, translation_key=key, device_id=device_id
    )
    hass.states.async_set(entity_id, state, attrs or {})


async def test_streams_and_tautulli(hass: HomeAssistant) -> None:
    _entity(
        hass, "jellyfin", "media_player.living_room", "playing",
        {"media_series_title": "North Line", "media_title": "The Junction", "media_season": 1, "media_episode": 6,
         "media_duration": 3000, "media_position": 1500, "friendly_name": "Living room", "supported_features": 1},
    )  # fmt: skip
    _entity(hass, "plex", "media_player.idle", "idle", {"media_title": "x"})
    _entity(hass, "jellyfin", "media_player.no_media", "playing", {})
    _entity(hass, "kodi", "media_player.other", "playing", {"media_title": "Elsewhere"})
    _entity(hass, "tautulli", "sensor.tautulli_watching", "2", key="watching_count")
    _entity(hass, "tautulli", "sensor.tautulli_transcode", "1", key="stream_count_transcode")
    _entity(hass, "tautulli", "sensor.tautulli_bw", "14.2", {"unit_of_measurement": "Mbit/s"}, key="total_bandwidth")
    entry = MockConfigEntry(domain="tautulli")
    entry.add_to_hass(hass)
    dev = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("tautulli", "sam")}, name="Sam"
    )
    _entity(hass, "tautulli", "sensor.sam_state", "playing", key="state", device_id=dev.id)
    _entity(hass, "tautulli", "sensor.sam_title", "Glass Garden", key="full_title", device_id=dev.id)
    _entity(hass, "tautulli", "sensor.sam_decision", "Direct Play", key="transcode_decision", device_id=dev.id)
    out = collect.streams(hass)
    assert [s["title"] for s in out["sessions"]] == ["North Line"]
    session = out["sessions"][0]
    assert session["episode"] == "The Junction" and session["progress"] == 50.0 and session["controls"]
    assert session["remaining"] == 25
    assert session["can_stop"] is False and session["can_next"] is False and session["volume"] is None
    assert out["tautulli"] == {"count": 2.0, "transcode": 1.0, "bandwidth": 14.2, "bandwidth_unit": "Mbit/s"}
    assert out["users"] == [
        {
            "user": "Sam",
            "title": "Glass Garden",
            "paused": False,
            "progress": None,
            "decision": "direct_play",
            "resolution": "",
        }
    ]


def test_items_of_shapes() -> None:
    # A list of records, records keyed by title one level down, and a torrent client's answer.
    listed = collect.items_of(
        {"episodes": [{"series_title": "North Line", "title": "Pilot", "season_number": 1, "episode_number": 1,
                       "air_date_utc": "2026-12-13T20:00:00Z"}]},
        "upcoming", "sonarr",
    )  # fmt: skip
    assert listed[0]["title"] == "North Line" and listed[0]["episode"] == "Pilot" and listed[0]["season"] == 1
    assert listed[0]["date"].startswith("2026-12-13T20:00")
    keyed = collect.items_of(
        {"all_torrents": {"qBittorrent": {"Film Pack": {"percent_done": "45.50", "status": "downloading",
                                                        "eta": "00:10:00"}}}},
        "torrent", "qbittorrent",
    )  # fmt: skip
    assert keyed == [
        {"app": "qbittorrent", "kind": "torrent", "title": "Film Pack", "episode": "", "season": None, "number": None,
         "date": None, "progress": 45.5, "status": "downloading", "eta": "00:10:00", "id": None}
    ]  # fmt: skip
    sized = collect.items_of([{"title": "Iron Meadow", "size": 100, "sizeleft": 25}], "queue", "radarr")
    assert sized[0]["progress"] == 75.0
    assert collect.items_of({"a": {"b": {}}}, "queue", "x") == []


async def test_lists_from_sensors(hass: HomeAssistant) -> None:
    """Without the apps' actions: what their sensors list."""
    _entity(
        hass, "sonarr", "sensor.sonarr_upcoming", "1", {"North Line": "S02E05", "friendly_name": "x"}, key="upcoming"
    )
    _entity(hass, "sonarr", "sensor.sonarr_queue", "1", {"Paper Kites S01E08": "41.00%"}, key="queue")
    _entity(hass, "qbittorrent", "sensor.qb_speed", "2.5", {"unit_of_measurement": "MB/s"}, key="download_speed")
    upcoming = await collect.upcoming(hass, 7)
    assert [(u["title"], u["season"], u["number"]) for u in upcoming] == [("North Line", 2, 5)]
    downloads = await collect.downloads(hass)
    assert [(i["title"], i["progress"]) for i in downloads["items"]] == [("Paper Kites", 41.0)]
    assert downloads["speeds"] == [{"app": "qbittorrent", "value": 2.5, "unit": "MB/s"}]


async def test_actions_preferred(hass: HomeAssistant, monkeypatch) -> None:
    """Where an app has get_upcoming, its answer is used (for each loaded entry), not the sensor. (A stand-in domain:
    registering an action of the real sonarr would make Home Assistant load its integration.)"""
    monkeypatch.setattr(collect, "ARR_APPS", ("sonarr_test",))
    entry = MockConfigEntry(domain="sonarr_test")
    entry.add_to_hass(hass)
    entry.mock_state(hass, __import__("homeassistant.config_entries", fromlist=["x"]).ConfigEntryState.LOADED)
    calls = []

    async def upcoming(call):
        calls.append(dict(call.data))
        return {"shows": {"Mapmakers": {"season_number": 3, "episode_number": 1, "air_date": "2026-12-15"}}}

    from homeassistant.core import SupportsResponse

    hass.services.async_register("sonarr_test", "get_upcoming", upcoming, supports_response=SupportsResponse.ONLY)
    _entity(hass, "sonarr_test", "sensor.sonarr_upcoming", "1", {"Ignored": "S01E01"}, key="upcoming")
    items = await collect.upcoming(hass, 9)
    assert calls == [{"entry_id": entry.entry_id}]
    assert [(i["title"], i["season"]) for i in items] == [("Mapmakers", 3)]
    assert items[0]["date"] is not None


async def test_long_calendar_window(hass: HomeAssistant, monkeypatch) -> None:
    """Use Sonarr's calendar past day 30 and cap the fallback for a second entry."""
    calendar = SimpleNamespace(platform="sonarr", entity_id="calendar.series", config_entry_id="first")
    monkeypatch.setattr(collect, "_entities", lambda *_: [calendar])
    monkeypatch.setattr(collect, "ARR_APPS", ("sonarr",))
    monkeypatch.setattr(collect, "_loaded", lambda *_: ["first", "second"])
    monkeypatch.setattr(type(hass.services), "has_service", lambda _, domain, service: domain == "sonarr")
    calls = []

    async def action(_, domain, service, data):
        if domain == "calendar":
            start = data["start_date_time"]
            assert data["end_date_time"] == start + timedelta(days=90)
            events = [
                {"summary": "North Line - S02E03 - Return", "start": (start + timedelta(days=n)).isoformat()}
                for n in (-1, 89, 90)
            ]
            return {"calendar.series": {"events": events}}
        calls.append(data)
        return {}

    monkeypatch.setattr(collect, "_action", action)
    items = await collect.upcoming(hass, 90)
    assert calls == [{"entry_id": "second", "days": 30}]
    assert [(i["title"], i["season"], i["number"], i["episode"]) for i in items] == [("North Line", 2, 3, "Return")]


async def test_server(hass: HomeAssistant) -> None:
    _entity(hass, "sonarr", "sensor.sonarr_disk", "1", {"/data": "120.50/931.51GB (12.94%)"}, key="diskspace")
    _entity(
        hass,
        "radarr",
        "sensor.radarr_disk_space_movies",
        "300",
        {"unit_of_measurement": "GB", "friendly_name": "Radarr movies"},
    )
    _entity(hass, "radarr", "sensor.radarr_movies", "842", key="movies")
    _entity(hass, "plex", "sensor.plex_library_films", "120", {"friendly_name": "Plex films", "library_type": "movie"})
    assert collect.disks(hass) == [
        {"path": "/data", "free": 120.5, "total": 931.51, "unit": "GB", "app": "sonarr"},
        {"path": "Radarr movies", "free": 300.0, "total": None, "unit": "GB", "app": "radarr"},
    ]
    assert sorted((lib["app"], lib["count"]) for lib in collect.libraries(hass)) == [("plex", 120), ("radarr", 842)]
    entry = MockConfigEntry(domain="jellyfin", title="Home server")
    entry.add_to_hass(hass)
    assert collect.services(hass) == [
        {"domain": "jellyfin", "name": "Jellyfin", "title": "Home server", "state": "retry"}
    ]
    assert collect.found(hass) == []


def test_eta() -> None:
    assert collect._eta("00:10:00") == "00:10:00"
    assert collect._eta("2400:00:00") is None  # qBittorrent's "unknown"
    assert collect._eta(8_640_000) is None and collect._eta("None") is None and collect._eta(None) is None
    assert collect._eta(3725) == "01:02:05"


async def test_starting_integration_is_not_broken(hass: HomeAssistant) -> None:
    from homeassistant.config_entries import ConfigEntryState

    entry = MockConfigEntry(domain="plex", title="Plex")
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.SETUP_IN_PROGRESS)
    assert collect.services(hass)[0]["state"] == "retry"
    entry.mock_state(hass, ConfigEntryState.SETUP_ERROR)
    assert collect.services(hass)[0]["state"] == "error"


async def test_embymedia_session(hass: HomeAssistant) -> None:
    _entity(hass, "embymedia", "media_player.tv", "playing", {"media_title": "The Coast"})
    (session,) = collect.streams(hass)["sessions"]
    assert session["app"] == "embymedia"
    assert session["title"] == "The Coast"


async def test_music_assistant_session_and_service(hass: HomeAssistant) -> None:
    from homeassistant.components.media_player import MediaPlayerEntityFeature
    from homeassistant.config_entries import ConfigEntryState

    _entity(
        hass,
        "music_assistant",
        "media_player.kitchen_speaker",
        "playing",
        {
            "media_title": "Nightcall",
            "media_artist": "Kavinsky",
            "media_album_name": "OutRun",
            "media_content_type": "music",
            "media_duration": 258,
            "media_position": 129,
            "friendly_name": "Kitchen speaker",
            "supported_features": int(MediaPlayerEntityFeature.PAUSE | MediaPlayerEntityFeature.PLAY_MEDIA),
        },
    )
    (session,) = collect.streams(hass)["sessions"]
    assert session["app"] == "music_assistant"
    assert session["title"] == "Nightcall"
    assert session["artist"] == "Kavinsky"
    assert session["album"] == "OutRun"
    assert session["device"] == "Kitchen speaker"
    assert session["progress"] == 50.0
    assert session["controls"] is True
    assert session["remaining"] == 2
    assert collect.players(hass, {"jellyfin": "abc", "plex": "77"}) == []
    entry = MockConfigEntry(domain="music_assistant", title="Music Assistant")
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.LOADED)
    assert collect.services(hass) == [
        {"domain": "music_assistant", "name": "Music Assistant", "title": "Music Assistant", "state": "ok"}
    ]
    assert collect.found(hass) == ["music_assistant"]
    entry.mock_state(hass, ConfigEntryState.NOT_LOADED)


async def test_session_controls_and_download_controls(hass: HomeAssistant) -> None:
    from homeassistant.components.media_player import MediaPlayerEntityFeature
    from homeassistant.config_entries import ConfigEntryState

    _entity(
        hass,
        "plex",
        "media_player.cinema",
        "playing",
        {
            "media_title": "Glass Garden",
            "media_duration": 6000,
            "media_position": 4200,
            "volume_level": 0.42,
            "supported_features": int(
                MediaPlayerEntityFeature.PAUSE
                | MediaPlayerEntityFeature.STOP
                | MediaPlayerEntityFeature.NEXT_TRACK
                | MediaPlayerEntityFeature.VOLUME_SET
            ),
        },
    )
    (session,) = collect.streams(hass)["sessions"]
    assert session["remaining"] == 30
    assert session["can_stop"] is True and session["can_next"] is True and session["volume"] == 42

    sab_entry = MockConfigEntry(domain="sabnzbd")
    sab_entry.add_to_hass(hass)
    sab_entry.mock_state(hass, ConfigEntryState.LOADED)
    hass.services.async_register("sabnzbd", "pause", lambda _call: None)
    hass.services.async_register("sabnzbd", "resume", lambda _call: None)
    _entity(hass, "sabnzbd", "sensor.sabnzbd_status", "Paused")
    _entity(hass, "qbittorrent", "switch.qb_alternative_speed", "on")
    _entity(hass, "transmission", "switch.tr_turtle_mode", "off")
    _entity(hass, "qbittorrent", "switch.qb_other", "on")

    controls = (await collect.downloads(hass))["controls"]
    assert controls == [
        {"app": "sabnzbd", "kind": "pause", "state": "paused"},
        {"app": "qbittorrent", "kind": "speed_limit", "entity_id": "switch.qb_alternative_speed", "state": "on"},
        {"app": "transmission", "kind": "speed_limit", "entity_id": "switch.tr_turtle_mode", "state": "off"},
    ]
    sab_entry.mock_state(hass, ConfigEntryState.NOT_LOADED)
