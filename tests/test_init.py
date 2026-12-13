"""Actions, sensors, the posters' view, the panel and the unload."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import Unauthorized

from custom_components.media_hub import panel
from custom_components.media_hub.const import DOMAIN
from custom_components.media_hub.images import MediaHubImageView

from .common import mock_seerr, setup_hub


async def test_actions(hass: HomeAssistant, aioclient_mock, hass_admin_user, hass_read_only_user) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    result = await hass.services.async_call(
        DOMAIN, "approve_request", {"request_id": 42}, blocking=True, return_response=True
    )
    assert result == {"request_id": 42, "status": "approved"}
    result = await hass.services.async_call(
        DOMAIN, "request", {"media_type": "movie", "tmdb_id": 603}, blocking=True, return_response=True
    )
    assert result == {"id": 99, "status": "pending"}
    with pytest.raises(Unauthorized):
        await hass.services.async_call(
            DOMAIN, "decline_request", {"request_id": 42}, blocking=True,
            context=Context(user_id=hass_read_only_user.id),
        )  # fmt: skip
    await hass.services.async_call(
        DOMAIN, "decline_request", {"request_id": 42}, blocking=True, context=Context(user_id=hass_admin_user.id)
    )
    assert hass.states.get("sensor.media_hub_pending_requests").attributes["media_hub"] is True
    assert hass.states.get("sensor.media_hub_streams").state == "0"
    assert hass.states.get("sensor.media_hub_downloads").state == "0"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_image_view(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get("https://image.tmdb.org/t/p/w342/abcdef123.jpg", content=b"jpeg")
    view = MediaHubImageView(hass)
    ok = await view.get(SimpleNamespace(), "w342", "abcdef123.jpg")
    assert ok.status == 200 and ok.body == b"jpeg" and ok.content_type == "image/jpeg"
    assert "max-age" in ok.headers["Cache-Control"]
    for size, name in (("w9999", "abcdef123.jpg"), ("w342", "../etc.jpg"), ("w342", "abc.exe"), ("w342", "x.jpg")):
        assert (await view.get(SimpleNamespace(), size, name)).status == 404
    aioclient_mock.get("https://image.tmdb.org/t/p/w185/missing12.jpg", status=404)
    assert (await view.get(SimpleNamespace(), "w185", "missing12.jpg")).status == 404


async def test_panel_needs_the_frontend(hass: HomeAssistant) -> None:
    """Without the frontend (tests, minimal setups) nothing is registered and nothing fails."""
    await panel.async_register_panel(hass)
    panel.async_unregister_panel(hass)
    import json

    manifest = json.loads((panel.FRONTEND_DIR.parent / "manifest.json").read_text(encoding="utf-8"))
    assert panel._version() == manifest["version"]


async def test_diagnostics_hide_the_key(hass: HomeAssistant, aioclient_mock) -> None:
    from custom_components.media_hub.diagnostics import async_get_config_entry_diagnostics

    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["options"]["seerr_api_key"] == "**REDACTED**" and diag["seerr"]["url"] == "**REDACTED**"
