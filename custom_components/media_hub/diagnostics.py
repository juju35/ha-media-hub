"""Diagnostics: the options (API key hidden) and the last state read."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_SEERR_KEY, CONF_SEERR_URL, CONF_WEBHOOK

REDACT = {CONF_SEERR_KEY, CONF_SEERR_URL, CONF_WEBHOOK, "url", "picture"}  # a player's artwork address holds an access token


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: Any) -> dict[str, Any]:
    hub = entry.runtime_data
    return async_redact_data(
        {"options": {**entry.data, **entry.options}, "seerr": hub.seerr, "state": hub.data}, REDACT
    )
