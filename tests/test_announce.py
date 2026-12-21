"""Events and notifications when a request moves on."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_capture_events, async_mock_service

from custom_components.media_hub import announce
from custom_components.media_hub.const import CONF_NOTIFY, CONF_USERS

from .common import REQUESTS, mock_seerr, setup_hub


def test_changes() -> None:
    before = [{"id": 1, "status": "pending"}, {"id": 2, "status": "approved"}, {"id": 3, "status": "pending"}]
    after = [
        {"id": 1, "status": "approved"},
        {"id": 2, "status": "available"},
        {"id": 3, "status": "declined"},
        {"id": 4, "status": "pending"},
    ]
    assert announce.changes(None, after) == []  # first read: nothing to compare
    assert [(e, r["id"]) for e, r in announce.changes(before, after)] == [
        (announce.EVENT_APPROVED, 1),
        (announce.EVENT_AVAILABLE, 2),
        (announce.EVENT_DECLINED, 3),
        (announce.EVENT_CREATED, 4),
    ]
    jump = announce.changes([{"id": 5, "status": "pending"}], [{"id": 5, "status": "available"}])
    assert [e for e, _ in jump] == [announce.EVENT_APPROVED, announce.EVENT_AVAILABLE]


def test_changes_processing_transition() -> None:
    assert [e for e, _ in announce.changes([{"id": 1, "status": "pending"}], [{"id": 1, "status": "processing"}])] == [
        announce.EVENT_APPROVED
    ]
    assert [e for e, _ in announce.changes([{"id": 2, "status": "failed"}], [{"id": 2, "status": "processing"}])] == [
        announce.EVENT_APPROVED
    ]
    assert announce.changes([{"id": 3, "status": "approved"}], [{"id": 3, "status": "processing"}]) == []
    assert [
        e for e, _ in announce.changes([{"id": 4, "status": "processing"}], [{"id": 4, "status": "available"}])
    ] == [announce.EVENT_AVAILABLE]


async def test_events_and_notification(hass: HomeAssistant, aioclient_mock, hass_admin_user) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass, options={CONF_USERS: {hass_admin_user.id: 3}})
    hass.states.async_set("person.sam", "home", {"user_id": hass_admin_user.id})
    approved = async_capture_events(hass, announce.EVENT_APPROVED)
    sent = async_mock_service(hass, "notify_hub", "send")
    # Request 42 (Sam's, pending) is now approved.
    moved = {"results": [{**REQUESTS["results"][0], "status": 2}, REQUESTS["results"][1]]}
    aioclient_mock.clear_requests()
    mock_seerr(aioclient_mock, **{"/request": moved})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert [e.data["request_id"] for e in approved] == [42]
    assert approved[0].data["requested_by"] == "Sam"
    assert sent[0].data["people"] == ["person.sam"] and "North Line" in sent[0].data["message"]


async def test_notification_off(hass: HomeAssistant, aioclient_mock, hass_admin_user) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass, options={CONF_USERS: {hass_admin_user.id: 3}, CONF_NOTIFY: False})
    hass.states.async_set("person.sam", "home", {"user_id": hass_admin_user.id})
    sent = async_mock_service(hass, "notify_hub", "send")
    moved = {"results": [{**REQUESTS["results"][0], "status": 3}, REQUESTS["results"][1]]}
    aioclient_mock.clear_requests()
    mock_seerr(aioclient_mock, **{"/request": moved})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert sent == []
