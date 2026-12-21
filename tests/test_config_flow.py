"""Set-up and options: Seerr is optional, checked when given; the options keep the settings saved by the panel."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.media_hub.const import (
    CONF_REQUESTS,
    CONF_SEERR_KEY,
    CONF_SEERR_URL,
    CONF_UPCOMING_DAYS,
    CONF_USERS,
    CONF_VERIFY_SSL,
    DOMAIN,
)

from .common import API, URL, mock_seerr, setup_hub


async def _start(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})


async def test_without_seerr(hass: HomeAssistant) -> None:
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SEERR_URL] == ""


async def test_with_seerr(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_SEERR_URL: f"{URL}/api/v1/", CONF_SEERR_KEY: " secret ", CONF_VERIFY_SSL: True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SEERR_URL] == URL
    assert result["data"][CONF_SEERR_KEY] == "secret"


async def test_errors(hass: HomeAssistant, aioclient_mock) -> None:
    result = await _start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_SEERR_URL: URL})
    assert result["errors"] == {CONF_SEERR_KEY: "key_required"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_SEERR_KEY: "k"})
    assert result["errors"] == {CONF_SEERR_URL: "url_required"}
    aioclient_mock.get(f"{API}/status", status=401)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_SEERR_URL: URL, CONF_SEERR_KEY: "k"}
    )
    assert result["errors"] == {"base": "invalid_auth"}
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{API}/status", exc=TimeoutError())
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_SEERR_URL: URL, CONF_SEERR_KEY: "k"}
    )
    assert result["errors"] == {"base": "cannot_connect"}
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{API}/status", text="<html>Sign in</html>")  # a proxy's page, not Seerr
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_SEERR_URL: URL, CONF_SEERR_KEY: "k"}
    )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_options_keep_users(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass, options={CONF_USERS: {"abc": 3}})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_SEERR_URL: URL, CONF_SEERR_KEY: "secret", CONF_REQUESTS: "admins", CONF_UPCOMING_DAYS: 7},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_USERS] == {"abc": 3}
    assert entry.options[CONF_REQUESTS] == "admins"
    assert entry.runtime_data.days == 7


async def test_options_keep_the_client(hass: HomeAssistant, aioclient_mock) -> None:
    """A setting that is not Seerr's keeps the client (and its cache); a new key makes a new one."""
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    client = entry.runtime_data.client
    hass.config_entries.async_update_entry(entry, options={CONF_UPCOMING_DAYS: 3})
    await hass.async_block_till_done()
    assert entry.runtime_data.client is client
    hass.config_entries.async_update_entry(entry, options={CONF_SEERR_KEY: "other"})
    await hass.async_block_till_done()
    assert entry.runtime_data.client is not client
