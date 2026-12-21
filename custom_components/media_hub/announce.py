"""What changed in the requests between two reads: Home Assistant events for the automations, and a notification to
the person who asked when their request is approved, declined or available.

Events (on the bus, for automations): media_hub_request_created, media_hub_request_approved,
media_hub_request_declined, media_hub_available — each with request_id, title, media_type, tmdb_id, requested_by and
status. Nothing is fired for the first read after a start (no previous state to compare with).
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import slugify

from .const import DOMAIN, TITLE

_LOGGER = logging.getLogger(__name__)

EVENT_CREATED = f"{DOMAIN}_request_created"
EVENT_APPROVED = f"{DOMAIN}_request_approved"
EVENT_DECLINED = f"{DOMAIN}_request_declined"
EVENT_AVAILABLE = f"{DOMAIN}_available"
# The changes the person who asked is told about, and the text of each (in the integration's translations).
NOTIFIED = {EVENT_APPROVED: "notify_approved", EVENT_DECLINED: "notify_declined", EVENT_AVAILABLE: "notify_available"}


def changes(before: list[dict[str, Any]] | None, after: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """The events between two lists of requests (None before: the first read, nothing to report). Only the last requests
    are read: one deleted lets an older one into the list, which is not a new request (its id is under the others')."""
    if before is None:
        return []
    old = {r.get("id"): r.get("status") for r in before}
    newest = max((rid for rid in old if isinstance(rid, int)), default=0)
    out = []
    for req in after:
        rid, status = req.get("id"), req.get("status")
        if rid not in old:
            if isinstance(rid, int) and rid < newest:
                continue
            out.append((EVENT_CREATED, req))
            if status == "available":
                out.append((EVENT_AVAILABLE, req))
            continue
        was = old[rid]
        if status == was:
            continue
        if status in ("approved", "processing") and was in ("pending", "failed"):
            out.append((EVENT_APPROVED, req))
        elif status == "declined":
            out.append((EVENT_DECLINED, req))
        elif status == "available":
            if was == "pending":
                out.append((EVENT_APPROVED, req))
            if was != "completed":  # a title back on the server after its removal: told the first time
                out.append((EVENT_AVAILABLE, req))
    return out


def event_data(req: dict[str, Any]) -> dict[str, Any]:
    return {
        "request_id": req.get("id"),
        "title": req.get("title"),
        "media_type": req.get("type"),
        "tmdb_id": req.get("tmdb_id"),
        "requested_by": req.get("user"),
        "status": req.get("status"),
    }


def people_of(hass: HomeAssistant, ha_user_ids: list[str]) -> list[str]:
    """The person entities of Home Assistant users."""
    return [
        state.entity_id for state in hass.states.async_all("person") if state.attributes.get("user_id") in ha_user_ids
    ]


def phones_of(hass: HomeAssistant, person: str) -> list[str]:
    """A person's Companion app notify services (notify.mobile_app_<device>), from their device trackers."""
    state = hass.states.get(person)
    if state is None:
        return []
    ent, dev = er.async_get(hass), dr.async_get(hass)
    out = []
    for tracker in state.attributes.get("device_trackers") or []:
        entry = ent.async_get(tracker)
        if entry is None or entry.platform != "mobile_app" or not entry.device_id:
            continue
        device = dev.async_get(entry.device_id)
        name = device and (device.name_by_user or device.name)
        service = f"mobile_app_{slugify(name)}" if name else None
        if service and hass.services.has_service("notify", service) and service not in out:
            out.append(service)
    return out


async def notify(hass: HomeAssistant, people: list[str], event: str, req: dict[str, Any]) -> None:
    """Tell the people who asked: through Notify Hub when it is installed (it knows their phones, quiet hours and
    channels), else straight to their Companion apps."""
    if not people:
        return
    language = hass.config.language
    texts = await async_get_translations(hass, language, "exceptions", [DOMAIN])
    key = f"component.{DOMAIN}.exceptions.{NOTIFIED[event]}.message"
    message = str(texts.get(key) or "{title}").replace("{title}", str(req.get("title") or ""))
    try:
        if hass.services.has_service("notify_hub", "send"):
            await hass.services.async_call(
                "notify_hub",
                "send",
                {"message": message, "title": TITLE, "people": people, "source": TITLE, "priority": "info"},
                blocking=True,
            )
            return
        for person in people:
            for service in phones_of(hass, person):
                await hass.services.async_call("notify", service, {"message": message, "title": TITLE}, blocking=True)
    except Exception:  # noqa: BLE001 - a notification failing never stops the hub
        _LOGGER.warning("Could not notify %s about %s", people, req.get("title"), exc_info=True)
