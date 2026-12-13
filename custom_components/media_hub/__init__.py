"""Media Hub: one sidebar panel for the whole media server — browse, search and request (Seerr), what is playing,
coming up and downloading, and the server's health — on top of the integrations already in Home Assistant."""

from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import (
    ATTR_IS_4K,
    ATTR_MEDIA_TYPE,
    ATTR_PROFILE_ID,
    ATTR_REQUEST_ID,
    ATTR_ROOT_FOLDER,
    ATTR_SEASONS,
    ATTR_SERVER_ID,
    ATTR_TMDB_ID,
    DOMAIN,
    MEDIA_TYPES,
    SERVICE_APPROVE,
    SERVICE_DECLINE,
    SERVICE_REQUEST,
)
from .hub import MediaHub
from .images import MediaHubImageView
from .panel import async_register_panel, async_unregister_panel
from .websocket import async_register_websocket

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type MediaHubConfigEntry = ConfigEntry[MediaHub]

REQUEST_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_MEDIA_TYPE): vol.In(MEDIA_TYPES),
        vol.Required(ATTR_TMDB_ID): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional(ATTR_SEASONS): vol.All(cv.ensure_list, [vol.All(vol.Coerce(int), vol.Range(min=1))]),
        vol.Optional(ATTR_IS_4K, default=False): cv.boolean,
        vol.Optional(ATTR_SERVER_ID): vol.Coerce(int),
        vol.Optional(ATTR_PROFILE_ID): vol.Coerce(int),
        vol.Optional(ATTR_ROOT_FOLDER): cv.string,
    }
)
MODERATE_SCHEMA = vol.Schema({vol.Required(ATTR_REQUEST_ID): vol.All(vol.Coerce(int), vol.Range(min=1))})


def hub_of(hass: HomeAssistant) -> MediaHub:
    # async_entries + state, not async_loaded_entries: that one only exists since Home Assistant 2025.x, and the
    # minimum supported here is 2024.12.
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")


async def _require_admin(hass: HomeAssistant, call: ServiceCall) -> None:
    """Approving or declining is for the automations and the administrators."""
    if not call.context.user_id:
        return
    user = await hass.auth.async_get_user(call.context.user_id)
    if user is None or not user.is_admin:
        raise Unauthorized(context=call.context)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async def request(call: ServiceCall) -> ServiceResponse:
        await _require_admin(hass, call)
        data = call.data
        return await hub_of(hass).request(
            data[ATTR_MEDIA_TYPE],
            data[ATTR_TMDB_ID],
            user_id=call.context.user_id,
            seasons=data.get(ATTR_SEASONS),
            is_4k=data.get(ATTR_IS_4K, False),
            server_id=data.get(ATTR_SERVER_ID),
            profile_id=data.get(ATTR_PROFILE_ID),
            root_folder=data.get(ATTR_ROOT_FOLDER),
        )

    async def approve(call: ServiceCall) -> ServiceResponse:
        await _require_admin(hass, call)
        await hub_of(hass).moderate(call.data[ATTR_REQUEST_ID], True)
        return {"request_id": call.data[ATTR_REQUEST_ID], "status": "approved"}

    async def decline(call: ServiceCall) -> ServiceResponse:
        await _require_admin(hass, call)
        await hub_of(hass).moderate(call.data[ATTR_REQUEST_ID], False)
        return {"request_id": call.data[ATTR_REQUEST_ID], "status": "declined"}

    optional = SupportsResponse.OPTIONAL
    hass.services.async_register(DOMAIN, SERVICE_REQUEST, request, REQUEST_SCHEMA, supports_response=optional)
    hass.services.async_register(DOMAIN, SERVICE_APPROVE, approve, MODERATE_SCHEMA, supports_response=optional)
    hass.services.async_register(DOMAIN, SERVICE_DECLINE, decline, MODERATE_SCHEMA, supports_response=optional)
    async_register_websocket(hass)
    if getattr(hass, "http", None) is not None:  # no web server (tests): no posters to serve
        hass.http.register_view(MediaHubImageView(hass))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MediaHubConfigEntry) -> bool:
    hub = MediaHub(hass, entry)
    entry.runtime_data = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await hub.async_start()
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await async_register_panel(hass)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: MediaHubConfigEntry) -> None:
    # Read live: a new Seerr address or key is used at once, without reloading.
    entry.runtime_data.async_options_updated()


async def async_unload_entry(hass: HomeAssistant, entry: MediaHubConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_unload()
        async_unregister_panel(hass)
    return unloaded
