"""The download clients' history: SABnzbd and NZBGet read from their own API, merged, newest first."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.media_hub import history

from .common import mock_seerr, setup_hub

LOADED = ConfigEntryState.LOADED
SAB = "http://sab.local:8080/sabnzbd"
NZB = "http://nzb.local:6789/jsonrpc"


_ENTRIES: list[MockConfigEntry] = []


@pytest.fixture(autouse=True)
def _not_loaded_at_teardown(hass: HomeAssistant):
    """The client entries are only pretended loaded: put back as not loaded, so the teardown loads nothing."""
    yield
    while _ENTRIES:
        _ENTRIES.pop().mock_state(hass, ConfigEntryState.NOT_LOADED)


def _add(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    _ENTRIES.append(entry)


def _sab_params(archive: str) -> dict[str, str]:
    return {"mode": "history", "output": "json", "apikey": "s3cr3t-key", "limit": "50", "archive": archive}


def _slot(nzo: str, name: str, when: int, status: str = "Completed", reason: str = "") -> dict:
    return {"nzo_id": nzo, "name": name, "completed": when, "bytes": 2_147_483_648, "status": status,
            "fail_message": reason}  # fmt: skip


def _sab(hass: HomeAssistant) -> None:
    _add(hass, MockConfigEntry(domain="sabnzbd", data={"url": SAB + "/", "api_key": "s3cr3t-key"}, state=LOADED))


def _nzbget(hass: HomeAssistant) -> None:
    data = {"host": "nzb.local", "port": 6789, "ssl": False, "username": "u", "password": "p", "verify_ssl": True}
    _add(hass, MockConfigEntry(domain="nzbget", data=data, state=LOADED))


async def test_no_client(hass: HomeAssistant) -> None:
    assert await history.download_history(hass) == {"items": [], "apps": [], "errors": []}


async def test_sabnzbd_history_and_archive_merged(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _sab(hass)
    aioclient_mock.get(
        f"{SAB}/api", params=_sab_params("0"),
        json={"history": {"slots": [
            _slot("a", "Glass Garden", 1_765_600_000),
            _slot("b", "North Line S01E02", 1_765_500_000, "Failed", "Unpacking failed, CRC error"),
            _slot("c", "Still Repairing", 1_765_650_000, "Repairing"),
        ]}},
    )  # fmt: skip
    # The archive: one job also in the history (kept once), one older.
    aioclient_mock.get(
        f"{SAB}/api", params=_sab_params("1"),
        json={"history": {"slots": [_slot("a", "Glass Garden", 1_765_600_000), _slot("d", "Old Film", 1_765_000_000)]}},
    )  # fmt: skip
    out = await history.download_history(hass)
    assert out["apps"] == ["sabnzbd"] and out["errors"] == []
    assert [i["title"] for i in out["items"]] == ["Glass Garden", "North Line S01E02", "Old Film"]
    failed = out["items"][1]
    assert failed["status"] == "failed" and failed["reason"] == "Unpacking failed, CRC error"
    assert out["items"][0] == {
        "app": "sabnzbd",
        "title": "Glass Garden",
        "date": "2025-12-13T04:26:40+00:00",
        "size": 2_147_483_648,
        "status": "completed",
        "reason": "",
    }
    # The API key never leaves the integration.
    assert "s3cr3t-key" not in str(out)


async def test_archive_only(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _sab(hass)
    aioclient_mock.get(f"{SAB}/api", params=_sab_params("0"), json={"history": {"slots": []}})
    aioclient_mock.get(
        f"{SAB}/api", params=_sab_params("1"), json={"history": {"slots": [_slot("d", "Old Film", 1_765_000_000)]}}
    )
    out = await history.download_history(hass)
    assert [i["title"] for i in out["items"]] == ["Old Film"]


async def test_nzbget_and_limit(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _sab(hass)
    _nzbget(hass)
    slots = [_slot(str(n), f"Job {n:02d}", 1_765_000_000 + n * 60) for n in range(55)]
    aioclient_mock.get(f"{SAB}/api", params=_sab_params("0"), json={"history": {"slots": slots}})
    aioclient_mock.get(f"{SAB}/api", params=_sab_params("1"), json={"history": {"slots": []}})
    aioclient_mock.post(
        NZB,
        json={"result": [
            {"Kind": "NZB", "NZBName": "Newest", "Status": "SUCCESS/ALL", "FileSizeMB": 700,
             "HistoryTime": 1_766_000_000},
            {"Kind": "NZB", "NZBName": "Broken", "Status": "FAILURE/PAR", "FileSizeMB": 300,
             "HistoryTime": 1_765_990_000},
            {"Kind": "NZB", "NZBName": "Removed", "Status": "DELETED/MANUAL", "HistoryTime": 1_765_980_000},
            {"Kind": "URL", "Name": "A fetch", "Status": "SUCCESS", "HistoryTime": 1_765_970_000},
        ]},
    )  # fmt: skip
    out = await history.download_history(hass)
    assert out["apps"] == ["sabnzbd", "nzbget"] and out["errors"] == []
    assert len(out["items"]) == history.HISTORY_LIMIT
    assert [i["title"] for i in out["items"][:3]] == ["Newest", "Broken", "Job 54"]
    assert out["items"][0]["size"] == 700 * 1024 * 1024
    assert out["items"][1]["status"] == "failed" and out["items"][1]["reason"] == "FAILURE/PAR"
    # The credentials go to NZBGet only, as basic auth.
    call = next(c for c in aioclient_mock.mock_calls if c[0] == "POST")
    assert call[2] == {"method": "history", "params": [False], "id": 1}


async def test_one_client_failing(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _sab(hass)
    _nzbget(hass)
    aioclient_mock.get(f"{SAB}/api", params=_sab_params("0"), json={"history": {"slots": [_slot("a", "Kept", 1)]}})
    aioclient_mock.get(f"{SAB}/api", params=_sab_params("1"), json={"history": {"slots": []}})
    aioclient_mock.post(NZB, status=500)
    out = await history.download_history(hass)
    assert [i["title"] for i in out["items"]] == ["Kept"]
    assert out["apps"] == ["sabnzbd"] and out["errors"] == ["nzbget"]


async def test_not_loaded_or_incomplete(hass: HomeAssistant) -> None:
    _add(hass, MockConfigEntry(domain="sabnzbd", data={"url": SAB, "api_key": "x"}, state=ConfigEntryState.SETUP_ERROR))
    _add(hass, MockConfigEntry(domain="nzbget", data={}, state=LOADED))
    out = await history.download_history(hass)
    assert out == {"items": [], "apps": [], "errors": ["nzbget"]}


async def test_for_administrators_only(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_seerr(aioclient_mock)
    entry = await setup_hub(hass)
    hub = entry.runtime_data
    job = {"app": "sabnzbd", "title": "Glass Garden", "date": None, "size": None, "status": "completed", "reason": ""}
    hub.data["history"] = {"items": [job], "apps": ["sabnzbd"], "errors": []}
    assert hub.state(admin=True)["history"]["items"] == [job]
    assert hub.state(admin=False)["history"] == {"items": [], "apps": [], "errors": []}
