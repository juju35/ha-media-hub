"""Actions, sensors, the posters' view, the panel and the unload."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import aiohttp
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
    assert hass.states.get("sensor.media_hub_open_issues").state == "1"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_search_action(hass: HomeAssistant, aioclient_mock, hass_read_only_user) -> None:
    from custom_components.media_hub.const import CONF_LIMITS

    mock_seerr(aioclient_mock)
    await setup_hub(hass, options={CONF_LIMITS: {hass_read_only_user.id: 10}})
    # Automation / no user context: returns results without age filtering.
    res = await hass.services.async_call(DOMAIN, "search", {"query": "glass"}, blocking=True, return_response=True)
    assert [r["id"] for r in res["results"]] == [603]
    # Non-admin limited to 10+: PG-13 movie (13) is filtered out.
    limited = await hass.services.async_call(
        DOMAIN,
        "search",
        {"query": "glass", "language": "fr"},
        blocking=True,
        return_response=True,
        context=Context(user_id=hass_read_only_user.id),
    )
    assert limited == {"results": []}


async def test_image_view(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get("https://image.tmdb.org/t/p/w342/abcdef123.jpg", content=b"jpeg")
    view = MediaHubImageView(hass)
    ok = await view.get(SimpleNamespace(), "w342", "abcdef123.jpg")
    assert ok.status == 200 and ok.body == b"jpeg" and ok.content_type == "image/jpeg"
    assert "max-age" in ok.headers["Cache-Control"]
    assert ok.headers["Content-Security-Policy"] == "default-src 'none'; sandbox"
    assert ok.headers["X-Content-Type-Options"] == "nosniff"
    for size, name in (
        ("w9999", "abcdef123.jpg"),
        ("w342", "../etc.jpg"),
        ("w342", "abc.exe"),
        ("w342", "x.jpg"),
        ("w342", "abcdef123.jpg\n"),
        ("original", "abcdef123.jpg"),
    ):
        assert (await view.get(SimpleNamespace(), size, name)).status == 404
    aioclient_mock.get("https://image.tmdb.org/t/p/w185/missing12.jpg", status=404)
    assert (await view.get(SimpleNamespace(), "w185", "missing12.jpg")).status == 404


class _Chunks:
    """A TMDB answer that arrives in pieces, optionally cut off after them."""

    def __init__(self, chunks: list[bytes], error: Exception | None = None, content_type: str = "image/jpeg") -> None:
        self.status = 200
        self.content = self
        self.content_type = content_type
        self._chunks, self._error = chunks, error

    def iter_chunked(self, _size: int):
        async def gen():
            for chunk in self._chunks:
                yield chunk
            if self._error:
                raise self._error

        return gen()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc) -> None:
        return None


async def _fetch(hass: HomeAssistant, answer: _Chunks):
    session = SimpleNamespace(get=lambda *_args, **_kwargs: answer)
    with patch("custom_components.media_hub.images.async_get_clientsession", return_value=session):
        return await MediaHubImageView(hass).get(SimpleNamespace(), "w342", "abcdef123.jpg")


async def test_image_view_reads_every_chunk(hass: HomeAssistant) -> None:
    """A short first read is not the whole image: every chunk up to EOF is kept."""
    ok = await _fetch(hass, _Chunks([b"a" * 16384, b"b" * 16384, b"c" * 17216]))
    assert ok.status == 200 and ok.body == b"a" * 16384 + b"b" * 16384 + b"c" * 17216


async def test_image_view_size_limit(hass: HomeAssistant) -> None:
    limit = 4 * 1024 * 1024
    ok = await _fetch(hass, _Chunks([b"x" * (limit - 1), b"x"]))
    assert ok.status == 200 and len(ok.body) == limit
    too_big = await _fetch(hass, _Chunks([b"x" * limit, b"x"]))
    assert too_big.status == 404 and "Cache-Control" not in too_big.headers


async def test_image_view_interrupted_transfer(hass: HomeAssistant) -> None:
    """A transfer cut off midway is never served (nor cached) as a whole image."""
    cut = await _fetch(hass, _Chunks([b"x" * 16384], aiohttp.ClientPayloadError("connection lost")))
    assert cut.status == 502 and "Cache-Control" not in cut.headers


async def test_image_view_rejects_non_image_content_type(hass: HomeAssistant) -> None:
    """An upstream HTML answer is refused instead of being cached or served."""
    bad = await _fetch(hass, _Chunks([b"<html>nope</html>"], content_type="text/html"))
    assert bad.status == 404 and "Cache-Control" not in bad.headers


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
    entry.runtime_data.data["streams"]["sessions"] = [{"title": "Glass Garden", "picture": "/api/x?token=secret-token"}]
    entry.runtime_data.data["services"] = [{"domain": "qbittorrent", "title": "http://192.0.2.7:8080", "state": "ok"}]
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert "192.0.2.7" not in str(diag) and diag["state"]["services"][0]["state"] == "ok"
    assert diag["options"]["seerr_api_key"] == "**REDACTED**" and diag["seerr"]["url"] == "**REDACTED**"
    assert diag["options"]["webhook_id"] == "**REDACTED**"
    assert "secret-token" not in str(diag) and diag["state"]["streams"]["sessions"][0]["title"] == "Glass Garden"
