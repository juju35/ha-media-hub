"""The calendar, the low disk space sensor and Seerr's webhook."""

from __future__ import annotations

from datetime import date, timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.media_hub.calendar import to_event
from custom_components.media_hub.const import CONF_DISK_ALERT, CONF_WEBHOOK, SIGNAL_UPDATED
from custom_components.media_hub.hub import STREAMS_DELAY, WEBHOOK_DELAY

from .common import mock_seerr, setup_hub


def test_to_event() -> None:
    day = to_event({"title": "Glass Garden", "date": "2026-12-20", "app": "radarr"})
    assert day.start == date(2026, 12, 20) and day.end == date(2026, 12, 21) and day.summary == "Glass Garden"
    timed = to_event({"title": "North Line", "season": 2, "number": 3, "episode": "Fog", "date": "2026-12-20T20:00Z"})
    assert timed.summary == "North Line · S02E03 · Fog" and timed.end - timed.start == timedelta(minutes=30)
    assert to_event({"title": "x"}) is None and to_event({"title": "x", "date": "soon"}) is None


async def test_calendar(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    hub = entry.runtime_data
    soon = (dt_util.now() + timedelta(days=2)).date().isoformat()
    today = dt_util.now().date().isoformat()
    hub.data["upcoming"] = [
        {"title": "Glass Garden", "date": soon, "app": "radarr"},
        {"title": "Paper Kites", "date": today, "app": "radarr"},  # all day today: going on now
    ]
    async_dispatcher_send(hass, SIGNAL_UPDATED)
    await hass.async_block_till_done()
    state = hass.states.get("calendar.media_hub_upcoming")
    assert state.attributes["message"] == "Paper Kites"
    found = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": "calendar.media_hub_upcoming", "duration": {"days": 7}},
        blocking=True,
        return_response=True,
    )
    assert [e["summary"] for e in found["calendar.media_hub_upcoming"]["events"]] == ["Paper Kites", "Glass Garden"]


async def test_low_disk_space(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass, options={CONF_DISK_ALERT: 50})
    hub = entry.runtime_data
    hub.data["disks"] = [
        {"path": "/movies", "free": 0.04, "unit": "TB"},
        {"path": "/tv", "free": 120, "unit": "GB"},
    ]
    async_dispatcher_send(hass, SIGNAL_UPDATED)
    await hass.async_block_till_done()
    state = hass.states.get("binary_sensor.media_hub_low_disk_space")
    assert state.state == "on" and state.attributes["folders"] == ["/movies: 0.04 TB"]
    hass.config_entries.async_update_entry(entry, options={CONF_DISK_ALERT: 0})
    await hass.async_block_till_done()
    assert hub.low_disks() == []


async def test_webhook(hass: HomeAssistant, aioclient_mock, hass_client_no_auth) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    webhook_id = entry.data[CONF_WEBHOOK]
    assert len(webhook_id) == 32 and webhook_id in (entry.runtime_data.webhook_url or "")
    client = await hass_client_no_auth()
    before = aioclient_mock.call_count
    for _ in range(5):  # a burst: one read, after it
        resp = await client.post(f"/api/webhook/{webhook_id}", json={"notification_type": "MEDIA_APPROVED"})
        assert resp.status == 200
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == before
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=WEBHOOK_DELAY + 1))
    await hass.async_block_till_done()
    reads = aioclient_mock.call_count - before
    assert reads > 0
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=2 * WEBHOOK_DELAY + 2))
    await hass.async_block_till_done()
    assert aioclient_mock.call_count - before == reads  # one read only
    assert (await client.get(f"/api/webhook/{webhook_id}")).status == 405
    # The id is kept across restarts.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.data[CONF_WEBHOOK] == webhook_id


async def test_reactive_streams_update(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    entry = er.async_get(hass).async_get_or_create(
        "media_player", "jellyfin", "living", suggested_object_id="jellyfin_living"
    )
    await setup_hub(hass)
    assert hass.states.get("sensor.media_hub_streams").state == "0"
    before = aioclient_mock.call_count
    hass.states.async_set(entry.entity_id, "playing", {"media_title": "Glass Garden"})
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=STREAMS_DELAY + 1))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.media_hub_streams").state == "1"
    assert aioclient_mock.call_count == before


async def test_service_problem_and_open_issues(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    hub = entry.runtime_data
    assert hass.states.get("sensor.media_hub_open_issues").state == "1"
    problem = hass.states.get("binary_sensor.media_hub_service_problem")
    assert problem.state == "off" and problem.attributes["services"] == []
    hub.data["services"] = [
        {"domain": "plex", "name": "Plex", "state": "ok"},
        {"domain": "radarr", "name": "Radarr", "state": "error"},
        {"domain": "sonarr", "name": "Sonarr", "state": "retry"},
        {"domain": "emby", "name": "Emby", "state": "retry", "retrying": True},
    ]
    hub.seerr["ok"] = False
    hub.data["issues"] = [{"status": "open"}, {"status": "resolved"}, {"status": "open"}]
    async_dispatcher_send(hass, SIGNAL_UPDATED)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.media_hub_open_issues").state == "2"
    problem = hass.states.get("binary_sensor.media_hub_service_problem")
    assert problem.state == "on" and problem.attributes["services"] == ["Radarr", "Emby", "Seerr"]


async def test_seerr_auth_repair_issue(hass: HomeAssistant, aioclient_mock) -> None:
    from homeassistant.helpers import issue_registry as ir

    from custom_components.media_hub.const import DOMAIN, REPAIR_SEERR_AUTH

    from .common import API

    mock_seerr(aioclient_mock)
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{API}/request", status=401)
    aioclient_mock.get(f"{API}/request/count", status=401)
    entry = await setup_hub(hass)
    reg = ir.async_get(hass)
    assert reg.async_get_issue(DOMAIN, REPAIR_SEERR_AUTH) is not None
    # Succeeding later clears the repair issue.
    aioclient_mock.clear_requests()
    mock_seerr(aioclient_mock)
    await entry.runtime_data.async_refresh()
    assert reg.async_get_issue(DOMAIN, REPAIR_SEERR_AUTH) is None
    # Re-create and verify unload clears it too.
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{API}/request", status=401)
    aioclient_mock.get(f"{API}/request/count", status=401)
    await entry.runtime_data.async_refresh()
    assert reg.async_get_issue(DOMAIN, REPAIR_SEERR_AUTH) is not None
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert reg.async_get_issue(DOMAIN, REPAIR_SEERR_AUTH) is None


async def test_entities_follow_without_new_data(hass: HomeAssistant, aioclient_mock, monkeypatch) -> None:
    """Seerr going down keeps the last requests read, a new threshold changes no disk: the sensors follow anyway."""
    from custom_components.media_hub import collect

    from .common import API

    monkeypatch.setattr(collect, "disks", lambda _hass: [{"path": "/tv", "free": 120, "unit": "GB"}])
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass, options={CONF_DISK_ALERT: 50})
    assert hass.states.get("binary_sensor.media_hub_service_problem").state == "off"
    assert hass.states.get("binary_sensor.media_hub_low_disk_space").state == "off"
    hass.config_entries.async_update_entry(entry, options={CONF_DISK_ALERT: 200})
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.media_hub_low_disk_space").state == "on"
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{API}/request", status=500)
    aioclient_mock.get(f"{API}/request/count", status=500)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    problem = hass.states.get("binary_sensor.media_hub_service_problem")
    assert problem.state == "on" and problem.attributes["services"] == ["Seerr"]
