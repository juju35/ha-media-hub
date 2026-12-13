"""Set up Media Hub: Seerr's address and API key (optional: without them the panel still shows what is playing,
coming up and downloading). The options change them, the days ahead and who may request."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_REQUESTS,
    CONF_SEERR_KEY,
    CONF_SEERR_URL,
    CONF_UPCOMING_DAYS,
    CONF_VERIFY_SSL,
    DEFAULT_UPCOMING_DAYS,
    DOMAIN,
    MAX_UPCOMING_DAYS,
    MIN_UPCOMING_DAYS,
    REQUESTS_EVERYONE,
    REQUESTS_FOR,
    TITLE,
)
from .seerr import SeerrAuthError, SeerrClient, SeerrError, normalize_url


async def validate(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, str]:
    """The errors of the form (empty: fine). No address: no Seerr, nothing to check."""
    url = normalize_url(data.get(CONF_SEERR_URL, ""))
    key = str(data.get(CONF_SEERR_KEY) or "").strip()
    if not url and not key:
        return {}
    if not url:
        return {CONF_SEERR_URL: "url_required"}
    if not key:
        return {CONF_SEERR_KEY: "key_required"}
    verify = bool(data.get(CONF_VERIFY_SSL, True))
    client = SeerrClient(async_get_clientsession(hass, verify_ssl=verify), url, key, verify)
    try:
        await client.check()
    except SeerrAuthError:
        return {"base": "invalid_auth"}
    except SeerrError:
        return {"base": "cannot_connect"}
    return {}


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    out[CONF_SEERR_URL] = normalize_url(out.get(CONF_SEERR_URL, ""))
    out[CONF_SEERR_KEY] = str(out.get(CONF_SEERR_KEY) or "").strip()
    return out


def _seerr_schema(values: dict[str, Any]) -> dict[Any, Any]:
    return {
        vol.Optional(
            CONF_SEERR_URL, description={"suggested_value": values.get(CONF_SEERR_URL, "")}
        ): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.URL)),
        vol.Optional(
            CONF_SEERR_KEY, description={"suggested_value": values.get(CONF_SEERR_KEY, "")}
        ): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
        vol.Optional(CONF_VERIFY_SSL, default=values.get(CONF_VERIFY_SSL, True)): bool,
    }


class MediaHubConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await validate(self.hass, user_input)
            if not errors:
                return self.async_create_entry(title=TITLE, data=_clean(user_input))
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(_seerr_schema(user_input or {})), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(_entry: ConfigEntry) -> OptionsFlow:
        return MediaHubOptionsFlow()


class MediaHubOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        current = {**self.config_entry.data, **self.config_entry.options}
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await validate(self.hass, user_input)
            if not errors:
                # The settings kept in the options but not in this form (the users' Seerr accounts) stay.
                return self.async_create_entry(data={**self.config_entry.options, **_clean(user_input)})
        values = user_input or current
        schema = {
            **_seerr_schema(values),
            vol.Optional(CONF_REQUESTS, default=values.get(CONF_REQUESTS, REQUESTS_EVERYONE)): selector.SelectSelector(
                selector.SelectSelectorConfig(options=list(REQUESTS_FOR), translation_key=CONF_REQUESTS)
            ),
            vol.Optional(
                CONF_UPCOMING_DAYS, default=int(values.get(CONF_UPCOMING_DAYS, DEFAULT_UPCOMING_DAYS))
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=MIN_UPCOMING_DAYS, max=MAX_UPCOMING_DAYS, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
        }
        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema), errors=errors)
