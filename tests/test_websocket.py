"""The panel's commands: what every user may do, and what is the administrators'."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.media_hub.const import CONF_REQUESTS, CONF_USERS

from .common import mock_seerr, setup_hub


async def _ws(client, **msg):
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def test_state_and_browse(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert state["counts"]["pending"] == 1 and state["can_request"] and state["admin"]
    assert state["seerr"]["ok"] is True and state["options"][CONF_REQUESTS] == "everyone"
    home = (await _ws(client, type="media_hub/home", language="en"))["result"]
    assert [i["title"] for i in home["recent"]] == ["Glass Garden"]
    assert home["upcoming"] == [] and home["trending"][0]["type"] == "tv"
    found = (await _ws(client, type="media_hub/search", query="glass"))["result"]["results"]
    assert found[0]["id"] == 603
    details = (await _ws(client, type="media_hub/details", media_type="tv", tmdb_id=1399))["result"]
    assert details["title"] == "North Line"
    assert (await _ws(client, type="media_hub/details", media_type="person", tmdb_id=1))["success"] is False
    options = (await _ws(client, type="media_hub/request_options", media_type="movie"))["result"]
    assert options["servers"][0]["name"] == "Radarr"
    users = (await _ws(client, type="media_hub/users"))["result"]
    assert [u["name"] for u in users["seerr"]] == ["Admin", "Sam"]


async def test_request_for_the_linked_account(
    hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user
) -> None:
    mock_seerr(aioclient_mock)
    await setup_hub(hass, options={CONF_USERS: {hass_admin_user.id: 3}})
    client = await hass_ws_client(hass)
    result = await _ws(client, type="media_hub/request", media_type="tv", tmdb_id=1399, seasons=[2], profile_id=6)
    assert result["result"] == {"id": 99, "status": "pending"}
    post = next(c for c in aioclient_mock.mock_calls if c[0] == "POST")
    assert post[2] == {"mediaType": "tv", "mediaId": 1399, "is4k": False, "seasons": [2], "profileId": 6, "userId": 3}
    assert "X-API-User" not in post[3]


async def test_non_admin(hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user) -> None:
    mock_seerr(aioclient_mock)
    MockConfigEntry(domain="qbittorrent", title="http://192.0.2.7:8080").add_to_hass(hass)
    entry = await setup_hub(hass, options={CONF_USERS: {"*": 4}})
    hass_admin_user.groups = []  # now a regular user
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert "options" not in state and "url" not in state["seerr"] and state["admin"] is False
    # Nor the integrations' titles (some hold an address), nor where a request goes.
    assert state["services"] and all("title" not in s for s in state["services"])
    assert state["requests"] and not {"server_id", "profile_id", "root_folder"} & set(state["requests"][0])
    # A request: the advanced options are dropped, made for "everyone else".
    result = await _ws(client, type="media_hub/request", media_type="movie", tmdb_id=603, profile_id=6, is_4k=True)
    assert result["success"]
    post = next(c for c in aioclient_mock.mock_calls if c[0] == "POST")
    # As that account, so that Seerr applies its approval rules (not those of the API key's administrator).
    assert post[2] == {"mediaType": "movie", "mediaId": 603, "is4k": False}
    assert post[3]["X-API-User"] == "4"
    for msg in (
        {"type": "media_hub/moderate", "request_id": 42, "approve": True},
        {"type": "media_hub/users"},
        {"type": "media_hub/save", CONF_REQUESTS: "admins"},
        {"type": "media_hub/request_options", "media_type": "movie"},
    ):
        assert (await _ws(client, **msg))["error"]["code"] == "unauthorized"
    hass.config_entries.async_update_entry(entry, options={CONF_REQUESTS: "admins"})
    await hass.async_block_till_done()
    result = await _ws(client, type="media_hub/request", media_type="movie", tmdb_id=603)
    assert result["error"]["code"] == "unauthorized"


async def test_moderate_and_save(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    client = await hass_ws_client(hass)
    assert (await _ws(client, type="media_hub/moderate", request_id=42, approve=True))["success"]
    assert (await _ws(client, type="media_hub/moderate", request_id=42, approve=False))["success"]
    posts = [str(c[1]) for c in aioclient_mock.mock_calls if c[0] == "POST"]
    assert posts[-2].endswith("/request/42/approve") and posts[-1].endswith("/request/42/decline")
    saved = await _ws(
        client, type="media_hub/save", requests_for="admins", upcoming_days=90, users={"u1": 3, "u2": None}
    )
    assert saved["success"]
    await hass.async_block_till_done()
    assert entry.options[CONF_REQUESTS] == "admins" and entry.options[CONF_USERS] == {"u1": 3}
    assert (await _ws(client, type="media_hub/state"))["result"]["days"] == 90
    assert not (await _ws(client, type="media_hub/save", upcoming_days=91))["success"]
    assert (await _ws(client, type="media_hub/state"))["result"]["phone_header"] == "normal"
    assert (await _ws(client, type="media_hub/save", phone_header="tall"))["success"]
    await hass.async_block_till_done()
    assert (await _ws(client, type="media_hub/state"))["result"]["phone_header"] == "tall"
    assert not (await _ws(client, type="media_hub/save", phone_header="huge"))["success"]


async def test_without_seerr(hass: HomeAssistant, hass_ws_client) -> None:
    await setup_hub(hass, seerr=False)
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert state["seerr"] == {"configured": False} and state["can_request"] is False
    result = await _ws(client, type="media_hub/home")
    assert result["error"]["code"] == "failed"


async def test_seerr_down(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    mock_seerr(aioclient_mock, **{"/request": None})
    aioclient_mock.clear_requests()
    from .common import API

    aioclient_mock.get(f"{API}/request", status=500)
    aioclient_mock.get(f"{API}/request/count", status=500)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert state["seerr"]["ok"] is False and state["seerr"]["error"] == "cannot_connect"
    assert state["requests"] == []


async def test_unlinked_user_cannot_request(
    hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user
) -> None:
    """Never as the API key's account (auto-approved) for someone who is not an administrator."""
    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert state["can_request"] is False and state["needs_account"] is True
    result = await _ws(client, type="media_hub/request", media_type="movie", tmdb_id=603)
    assert result["success"] is False
    assert not [c for c in aioclient_mock.mock_calls if c[0] == "POST"]


async def test_admin_unlinked_requests_as_the_api_account(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert state["can_request"] is True and state["needs_account"] is False
    assert (await _ws(client, type="media_hub/request", media_type="movie", tmdb_id=603))["success"]
    post = next(c for c in aioclient_mock.mock_calls if c[0] == "POST")
    assert "userId" not in post[2]


async def test_refresh_throttled(hass: HomeAssistant, aioclient_mock, hass_ws_client) -> None:
    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    client = await hass_ws_client(hass)
    calls = aioclient_mock.call_count
    for _ in range(3):
        assert (await _ws(client, type="media_hub/refresh"))["success"]
    assert aioclient_mock.call_count == calls  # read at set-up, under 10 s ago: nothing asked again


async def test_play_available(hass, aioclient_mock, hass_ws_client, monkeypatch):
    from homeassistant.components.media_player import MediaPlayerEntityFeature
    from pytest_homeassistant_custom_component.common import async_mock_service

    from .common import MOVIE
    from .test_collect import _entity

    monkeypatch.setitem(MOVIE["mediaInfo"], "jellyfinMediaId", "abc")
    monkeypatch.setitem(MOVIE["mediaInfo"], "ratingKey", "77")
    mock_seerr(aioclient_mock)
    await setup_hub(hass)
    calls = async_mock_service(hass, "media_player", "play_media")
    for app in ("embymedia", "plex", "kodi", "music_assistant"):
        _entity(
            hass, app, f"media_player.{app}", "idle", {"supported_features": int(MediaPlayerEntityFeature.PLAY_MEDIA)}
        )
    client = await hass_ws_client(hass)
    title = {"media_type": "movie", "tmdb_id": 603}
    details = (await _ws(client, type="media_hub/details", **title))["result"]
    assert {p["platform"] for p in details["players"]} == {"embymedia", "plex"}
    for app in ("embymedia", "plex"):
        assert (await _ws(client, type="media_hub/play", player=f"media_player.{app}", **title))["success"]
    assert not (await _ws(client, type="media_hub/play", player="media_player.music_assistant", **title))["success"]
    assert calls[0].data["media_content_id"] == "abc"
    assert calls[1].data["media_content_id"] == '{"rating_key": 77}'
    hass.states.async_set("media_player.plex", "unavailable")
    assert not (await _ws(client, type="media_hub/play", player="media_player.plex", **title))["success"]
    assert len(calls) == 2
