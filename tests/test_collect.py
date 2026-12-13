"""Reading the server's state from the integrations in Home Assistant (no server talked to)."""

from __future__ import annotations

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
