"""The family's extras (similar titles, a person's page, browsing, "Mine", problems) and the administrators' tools."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.media_hub.const import CONF_LIMITS, CONF_USERS

from .common import API, MOVIE, SERIES, mock_seerr, setup_hub


async def _ws(client, **msg):
    await client.send_json_auto_id(msg)
    return await client.receive_json()


def _calls(aioclient_mock, method: str, path: str) -> list:
    return [c for c in aioclient_mock.mock_calls if c[0] == method and str(c[1]) == f"{API}{path}"]


async def test_family(hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user) -> None:
    mock_seerr(aioclient_mock)
    await setup_hub(hass, options={CONF_USERS: {hass_admin_user.id: 3}})
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    related = (await _ws(client, type="media_hub/related", media_type="tv", tmdb_id=1399))["result"]["results"]
    assert [i["id"] for i in related] == [603]  # no recommendation: the similar titles
    details = (await _ws(client, type="media_hub/details", media_type="movie", tmdb_id=603))["result"]
    assert details["cast"][0]["id"] == 7 and details["media_id"] == 31
    person = (await _ws(client, type="media_hub/person", person_id=7))["result"]
    assert person["name"] == "Robin Vale" and person["titles"][0]["role"] == "Ivy"
    filters = (await _ws(client, type="media_hub/filters", media_type="movie"))["result"]
    assert filters["genres"] == [{"id": 18, "name": "Drama"}] and filters["providers"][0]["name"] == "Netflix"
    browse = await _ws(client, type="media_hub/browse", media_type="movie", genre=18, provider=8)
    assert browse["result"]["results"][0]["id"] == 603
    me = (await _ws(client, type="media_hub/me"))["result"]
    assert me["seerr_id"] == 3 and me["quota"]["movie"]["remaining"] == 3
    # A problem, reported by anyone: the reporter's name is added (the issue is made with the API key).
    sent = await _ws(
        client, type="media_hub/report", media_type="movie", tmdb_id=603, kind="audio", message=" No sound "
    )
    assert sent["success"]
    body = _calls(aioclient_mock, "POST", "/issue")[0][2]
    assert body["issueType"] == 2 and body["mediaId"] == 31 and body["message"].startswith("No sound\n\n— ")
    # The administrators' tools are not theirs.
    for msg in (
        {"type": "media_hub/manage", "request_id": 42, "action": "delete"},
        {"type": "media_hub/issue_status", "issue_id": 5, "resolved": True},
        {"type": "media_hub/torrent", "entry_id": "x", "torrent_id": 1, "start": False},
    ):
        assert (await _ws(client, **msg))["error"]["code"] == "unauthorized"


async def test_report_not_in_library(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    mock_seerr(aioclient_mock, **{"/movie/603": {"id": 603, "title": "Glass Garden"}})
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    sent = await _ws(client, type="media_hub/report", media_type="movie", tmdb_id=603, kind="video", message="x")
    assert sent["success"] is False and _calls(aioclient_mock, "POST", "/issue") == []


async def test_admin_tools(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert state["issues"][0]["id"] == 5 and state["issues"][0]["status"] == "open"
    assert (await _ws(client, type="media_hub/manage", request_id=42, action="retry"))["success"]
    assert _calls(aioclient_mock, "POST", "/request/42/retry")
    update = await _ws(
        client, type="media_hub/manage", request_id=42, action="update", media_type="tv", seasons=[2], profile_id=6
    )
    assert update["success"]
    put = _calls(aioclient_mock, "PUT", "/request/42")[0][2]
    assert put["mediaType"] == "tv" and put["seasons"] == [2] and put["profileId"] == 6
    assert (await _ws(client, type="media_hub/manage", request_id=42, action="delete"))["success"]
    assert _calls(aioclient_mock, "DELETE", "/request/42")
    assert (await _ws(client, type="media_hub/issue_status", issue_id=5, resolved=True))["success"]
    assert _calls(aioclient_mock, "POST", "/issue/5/resolved")
    # Transfers: only a client whose transfers Home Assistant drives (Transmission).
    off = await _ws(client, type="media_hub/torrent", entry_id="abc", torrent_id=4, start=False)
    assert off["success"] is False
    stopped = async_mock_service(hass, "transmission", "stop_torrent")
    assert (await _ws(client, type="media_hub/torrent", entry_id="abc", torrent_id=4, start=False))["success"]
    assert stopped[0].data == {"entry_id": "abc", "id": 4}


async def test_browse_rankings(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    trend = {"results": [{**SERIES, "mediaType": "tv"}, {**MOVIE, "mediaType": "movie"}], "totalPages": 1}
    movies = {"results": [MOVIE], "totalPages": 3}
    mock_seerr(aioclient_mock, **{"/discover/trending": trend, "/discover/movies": movies})
    await setup_hub(hass)
    client = await hass_ws_client(hass)

    def asked(path: str) -> dict:
        urls = [c[1] for c in aioclient_mock.mock_calls if c[0] == "GET" and c[1].path == f"/api/v1{path}"]
        return dict(urls[-1].query)

    # Films, as they are: popular first, more pages to read.
    first = (await _ws(client, type="media_hub/browse", media_type="movie"))["result"]
    assert first["results"][0]["id"] == 603 and first["more"] is True
    assert asked("/discover/movies")["sortBy"] == "popularity.desc"
    last = (await _ws(client, type="media_hub/browse", media_type="movie", page=3))["result"]
    assert last["more"] is False
    # Top rated: enough votes; recently released: dated, a few votes.
    await _ws(client, type="media_hub/browse", media_type="movie", ranking="rated")
    assert asked("/discover/movies")["voteCountGte"] == "100"
    await _ws(client, type="media_hub/browse", media_type="movie", ranking="recent", genre=18)
    recent = asked("/discover/movies")
    assert recent["sortBy"] == "primary_release_date.desc" and recent["genre"] == "18"
    assert recent["primaryReleaseDateLte"] >= recent["primaryReleaseDateGte"]
    # Trends: no genre nor platform, and only the kind asked for (an older Seerr mixes them).
    week = (await _ws(client, type="media_hub/browse", media_type="tv", ranking="week", genre=18))["result"]
    assert [i["type"] for i in week["results"]] == ["tv"] and week["more"] is False
    query = asked("/discover/trending")
    assert query["timeWindow"] == "week" and query["mediaType"] == "tv" and "genre" not in query
    # An unknown ranking is refused.
    assert (await _ws(client, type="media_hub/browse", media_type="movie", ranking="best"))["success"] is False


async def test_details_cache_invalidated_on_request_changes(hass: HomeAssistant, aioclient_mock, hass_ws_client):
    from .common import REQUESTS

    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    hub = entry.runtime_data
    client = await hass_ws_client(hass)

    def tv_calls() -> int:
        return sum(1 for c in aioclient_mock.mock_calls if c[0] == "GET" and c[1].path == "/api/v1/tv/1399")

    before = tv_calls()
    # Initial details lookup hits cache populated at setup.
    assert (await _ws(client, type="media_hub/details", media_type="tv", tmdb_id=1399))["success"]
    assert tv_calls() == before
    # An unchanged refresh keeps the cached details.
    await hub.async_refresh()
    assert (await _ws(client, type="media_hub/details", media_type="tv", tmdb_id=1399))["success"]
    assert tv_calls() == before
    # Updating a request invalidates the title's cached details.
    assert (await _ws(client, type="media_hub/manage", request_id=42, action="update", media_type="tv"))["success"]
    assert (await _ws(client, type="media_hub/details", media_type="tv", tmdb_id=1399))["success"]
    assert tv_calls() == before + 1
    # A request status change or removal detected during refresh also invalidates cached details.
    aioclient_mock.clear_requests()
    mock_seerr(aioclient_mock, **{"/request": {"results": [REQUESTS["results"][1]]}})
    before_refresh = tv_calls()
    await hub.async_refresh()
    assert (await _ws(client, type="media_hub/details", media_type="tv", tmdb_id=1399))["success"]
    assert tv_calls() == before_refresh + 1


async def test_collection_and_parental(hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user) -> None:
    part_ok = {
        "id": 604,
        "title": "Garden Dawn",
        "releaseDate": "2023-05-01",
        "releases": {"results": [{"iso_3166_1": "US", "release_dates": [{"certification": "PG"}]}]},
    }
    part_18 = {
        "id": 606,
        "title": "Garden Night",
        "releaseDate": "2026-01-01",
        "releases": {"results": [{"iso_3166_1": "US", "release_dates": [{"certification": "R"}]}]},
    }
    collection = {
        "id": 10,
        "name": "Garden Saga",
        "parts": [
            {"id": 607, "title": "Undated Part"},
            part_18,
            part_ok,
            {"id": 605, "title": "Adult Part", "adult": True, "releaseDate": "2024-01-01"},
        ],
    }
    mock_seerr(
        aioclient_mock,
        **{
            "/movie/603": {**MOVIE, "collection": {"id": 10, "name": "Garden Saga"}},
            "/movie/604": part_ok,
            "/movie/606": part_18,
            "/movie/607": {"id": 607, "title": "Undated Part"},
            "/collection/10": collection,
        },
    )
    await setup_hub(hass, options={CONF_LIMITS: {hass_admin_user.id: 12}})
    client = await hass_ws_client(hass)
    details = (await _ws(client, type="media_hub/details", media_type="movie", tmdb_id=603))["result"]
    assert details["collection"] == {"id": 10, "name": "Garden Saga"}
    # Admin: sorted by release year (undated last), adult part filtered out.
    admin_col = (await _ws(client, type="media_hub/collection", collection_id=10))["result"]
    assert admin_col["name"] == "Garden Saga"
    assert [p["id"] for p in admin_col["parts"]] == [604, 606, 607]
    # Cached on second call.
    calls = len([c for c in aioclient_mock.mock_calls if c[1].path == "/api/v1/collection/10"])
    await _ws(client, type="media_hub/collection", collection_id=10)
    assert len([c for c in aioclient_mock.mock_calls if c[1].path == "/api/v1/collection/10"]) == calls
    # Non-admin limited to 12: R-rated part is filtered out, unrated and PG stay.
    hass_admin_user.groups = []
    user_col = (await _ws(client, type="media_hub/collection", collection_id=10))["result"]
    assert [p["id"] for p in user_col["parts"]] == [604, 607]
    # A title beyond the limit doesn't give its saga away.
    blocked = (await _ws(client, type="media_hub/details", media_type="movie", tmdb_id=603))["result"]
    assert blocked["blocked"] is True and blocked["collection"] is None
    assert (await _ws(client, type="media_hub/collection", collection_id=0))["success"] is False


async def test_browse_decade_and_min_rating(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    movies = {"results": [MOVIE], "totalPages": 1}
    tv = {"results": [SERIES], "totalPages": 1}
    mock_seerr(aioclient_mock, **{"/discover/movies": movies, "/discover/tv": tv})
    await setup_hub(hass)
    client = await hass_ws_client(hass)

    def asked(path: str) -> dict:
        urls = [c[1] for c in aioclient_mock.mock_calls if c[0] == "GET" and c[1].path == f"/api/v1{path}"]
        return dict(urls[-1].query)

    # 1990s movies with rating >= 7 (default min vote count 20).
    res = await _ws(client, type="media_hub/browse", media_type="movie", decade=1990, min_rating=7)
    assert res["success"]
    q = asked("/discover/movies")
    assert q["primaryReleaseDateGte"] == "1990-01-01" and q["primaryReleaseDateLte"] == "1999-12-31"
    assert q["voteAverageGte"] == "7" and q["voteCountGte"] == "20"
    # Rated ranking keeps its higher voteCountGte (100).
    await _ws(client, type="media_hub/browse", media_type="movie", ranking="rated", min_rating=8)
    q = asked("/discover/movies")
    assert q["voteAverageGte"] == "8" and q["voteCountGte"] == "100"
    # TV uses firstAirDate; 2020 has no upper bound; 1970 has no lower bound.
    await _ws(client, type="media_hub/browse", media_type="tv", decade=2020)
    q = asked("/discover/tv")
    assert q["firstAirDateGte"] == "2020-01-01" and "firstAirDateLte" not in q
    await _ws(client, type="media_hub/browse", media_type="tv", decade=1970)
    q = asked("/discover/tv")
    assert "firstAirDateGte" not in q and q["firstAirDateLte"] == "1979-12-31"
    # Nobody has voted yet for what is not out: no minimum rating there.
    await _ws(client, type="media_hub/browse", media_type="movie", ranking="upcoming", min_rating=7)
    q = asked("/discover/movies")
    assert "voteAverageGte" not in q and "voteCountGte" not in q
    # Invalid values are refused.
    assert (await _ws(client, type="media_hub/browse", media_type="movie", decade=1995))["success"] is False
    assert (await _ws(client, type="media_hub/browse", media_type="movie", min_rating=9))["success"] is False


async def test_downloader_control(hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user) -> None:
    from homeassistant.helpers import entity_registry as er

    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    reg = er.async_get(hass)
    reg.async_get_or_create("button", "sabnzbd", "pause", suggested_object_id="sab_pause", translation_key="pause")
    reg.async_get_or_create("switch", "qbittorrent", "alt_speed", suggested_object_id="qb_alternative_speed")
    reg.async_get_or_create("switch", "qbittorrent", "other", suggested_object_id="qb_other")
    reg.async_get_or_create("switch", "light", "unrelated", suggested_object_id="unrelated")
    pressed = async_mock_service(hass, "button", "press")
    assert (await _ws(client, type="media_hub/downloader_control", entity_id="button.sab_pause"))["success"]
    assert pressed[0].data == {"entity_id": "button.sab_pause"}
    toggled = async_mock_service(hass, "switch", "toggle")
    ok = await _ws(client, type="media_hub/downloader_control", entity_id="switch.qb_alternative_speed")
    assert ok["success"] and toggled[0].data == {"entity_id": "switch.qb_alternative_speed"}
    # Non-speed switches and unrelated switches are refused.
    for bad in ("switch.qb_other", "switch.unrelated", "switch.missing"):
        res = await _ws(client, type="media_hub/downloader_control", entity_id=bad)
        assert res["success"] is False
    # Non-admins are refused.
    hass_admin_user.groups = []
    res = await _ws(client, type="media_hub/downloader_control", entity_id="button.sab_pause")
    assert res["error"]["code"] == "unauthorized"


async def test_reports_are_limited(hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user) -> None:
    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    report = {"type": "media_hub/report", "media_type": "movie", "tmdb_id": 603, "kind": "audio", "message": "No sound"}
    client = await hass_ws_client(hass)
    for _ in range(6):  # an administrator: no limit
        assert (await _ws(client, **report))["success"]
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    assert [(await _ws(client, **report))["success"] for _ in range(6)] == [True] * 5 + [False]
    assert len(_calls(aioclient_mock, "POST", "/issue")) == 11
