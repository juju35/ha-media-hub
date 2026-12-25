"""Parental control: ratings as ages, and what a limited user is shown."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from custom_components.media_hub.const import CONF_LIMITS, CONF_USERS
from custom_components.media_hub.parental import age_for, age_of, allowed

from .common import mock_seerr, setup_hub


def test_age_of() -> None:
    assert [age_of(r) for r in ("U", "PG-13", "TV-MA", "-16", "FSK 12", "12A", "", None, "NR")] == [
        0, 13, 17, 16, 12, 12, None, None, None
    ]  # fmt: skip


def test_age_for() -> None:
    ratings = {"FR": "-12", "US": "R", "DE": "16"}
    assert age_for(ratings, "FR") == 12  # the home country first
    assert age_for(ratings, "IT") == 17  # then the United States
    assert age_for({"DE": "16", "GB": "12A"}, "IT") == 16  # then the highest
    assert age_for({}, "FR") is None
    assert age_for({"IN": "A"}, "IN") == 18 and age_for({"IN": "A", "DE": "12"}, "FR") == 18  # India: adults only
    assert age_for({"IN": "UA"}, "IN") == 12 and age_for({"ES": "A"}, "ES") == 0


def test_allowed() -> None:
    assert allowed(18, False, None)  # no limit
    assert allowed(12, False, 12) and not allowed(13, False, 12)
    assert allowed(None, False, 6)  # unknown rating: shown
    assert not allowed(0, True, 18)  # adult: never


async def _ws(client, **msg):
    await client.send_json_auto_id(msg)
    return await client.receive_json()


async def test_limited_user(hass: HomeAssistant, aioclient_mock, hass_ws_client, hass_admin_user) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass, options={CONF_USERS: {hass_admin_user.id: 3}, CONF_LIMITS: {hass_admin_user.id: 12}})
    playing = {"sessions": [{"title": "Night Shift"}], "tautulli": {"count": 1}, "users": [{"title": "Night Shift"}]}
    entry.runtime_data.data["streams"] = playing
    client = await hass_ws_client(hass)
    # An administrator is never limited.
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert len(state["requests"]) == 2 and len(state["issues"]) == 1
    assert state["streams"] == playing and state["counts"]["streams"] == 1
    assert (await _ws(client, type="media_hub/details", media_type="movie", tmdb_id=603))["result"]["blocked"] is False
    hass_admin_user.groups = []
    client = await hass_ws_client(hass)
    state = (await _ws(client, type="media_hub/state"))["result"]
    assert state["age_limit"] == 12
    assert state["requests"] == [] and state["issues"] == []  # TV-MA and PG-13: beyond 12
    assert state["upcoming"] == [] and state["downloads"]["items"] == []  # the *arr titles can't be rated
    assert state["streams"] == {"sessions": [], "tautulli": None, "users": []} and state["counts"]["streams"] == 0
    details = (await _ws(client, type="media_hub/details", media_type="movie", tmdb_id=603))["result"]
    assert details["age"] == 13 and details["blocked"] is True
    assert details["poster"] is None and details["backdrop"] is None and details["overview"] == ""
    assert details["cast"] == [] and details["trailer"] is None and details["media_url"] is None
    assert details["makers"] == [] and details["genres"] == [] and details["seasons"] == []
    assert details["title"] == "" and "Glass Garden" not in str(details)
    found = (await _ws(client, type="media_hub/search", query="glass"))["result"]
    assert all(i["id"] != 603 for i in found["results"])
    assert found["people"][0]["id"] == 7 and found["people"][0]["known_for"] == []  # titles above the limit unnamed
    browse = (await _ws(client, type="media_hub/browse", media_type="movie"))["result"]["results"]
    assert browse == []
    person = (await _ws(client, type="media_hub/person", person_id=7))["result"]
    assert person["titles"] == []  # PG-13 and TV-MA both above 12
    result = await _ws(client, type="media_hub/request", media_type="movie", tmdb_id=603)
    assert result["error"]["code"] == "unauthorized"
    report = await _ws(
        client, type="media_hub/report", media_type="movie", tmdb_id=603, kind="audio", message="No sound"
    )
    assert report["error"]["code"] == "unauthorized"
