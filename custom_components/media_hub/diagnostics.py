"""Diagnostics: the options (API key hidden) and the last state read."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_SEERR_KEY, CONF_SEERR_URL, CONF_WEBHOOK

# "picture": the address of a player's artwork holds an access token.
REDACT = {CONF_SEERR_KEY, CONF_SEERR_URL, CONF_WEBHOOK, "url", "picture"}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: Any) -> dict[str, Any]:
    hub = entry.runtime_data
    # An integration's title may be the address of its app.
    services = [{**s, "title": REDACTED} for s in hub.data.get("services") or []]
    state = {**hub.data, "services": services}
    return async_redact_data({"options": {**entry.data, **entry.options}, "seerr": hub.seerr, "state": state}, REDACT)
