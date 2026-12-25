"""The Seerr client: addresses, results, details, requests and the cache."""

from __future__ import annotations

import asyncio

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.media_hub.seerr import (
    SeerrAuthError,
    SeerrClient,
    SeerrError,
    details_of,
    lang_of,
    normalize_url,
    title_of,
)

from .common import API, MOVIE, SERIES, URL, mock_seerr


def test_normalize_url() -> None:
    assert normalize_url(" seerr.local:5055/ ") == "http://seerr.local:5055"
    assert normalize_url("https://s.example/api/v1") == "https://s.example"
    assert normalize_url("") == ""
    assert lang_of("sr-Latn") == "sr" and lang_of("pt-BR") == "pt-BR" and lang_of(None) == "en"


def test_shapes() -> None:
    item = title_of({**MOVIE, "mediaType": "movie"})
    assert item == {
        "id": 603, "type": "movie", "title": "Glass Garden", "year": 2025, "poster": "/abcdef123.jpg",
        "backdrop": None, "overview": "A gardener finds a door.", "rating": 7.4, "status": "available",
    }  # fmt: skip
    tv = details_of("tv", SERIES)
    assert [s["number"] for s in tv["seasons"]] == [1, 2]  # no specials
    assert tv["seasons"][0]["status"] == "available" and tv["seasons"][1]["status"] == "unknown"
    assert tv["status"] == "partial"
    unsafe = {**MOVIE, "relatedVideos": [{"type": "Trailer", "url": "javascript:alert(1)"}]}
    assert details_of("movie", unsafe)["trailer"] is None
    movie = details_of("movie", MOVIE)
    assert movie["trailer"].startswith("https://www.youtube.com/")
    assert movie["cast"][0] == {"id": 7, "name": "Robin Vale", "character": "Ivy", "photo": "/robin123.jpg"}
    assert movie["media_id"] == 31 and movie["certifications"] == {"US": "PG-13"}
    assert movie["requested"] == [7]
    assert movie["genres"] == [{"id": 18, "name": "Drama"}]
    assert movie["makers"] == [{"id": 21, "name": "Ada Finch"}]  # the directors, each once
    assert tv["makers"] == [{"id": 23, "name": "Mia Rowe"}]
    assert movie["collection"] is None
    saga = details_of("movie", {**MOVIE, "collection": {"id": 10, "name": "Garden Saga"}})
    assert saga["collection"] == {"id": 10, "name": "Garden Saga"}
    assert tv["collection"] is None


async def test_search_and_cache(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    found, people = await client.search("glass garden", "fr")
    assert [r["title"] for r in found] == ["Glass Garden"]
    # Someone without an id has no page: left out.
    assert people == [
        {"id": 7, "name": "Robin Vale", "photo": "/robin123.jpg", "known_for": ["Glass Garden", "North Line"]}
    ]
    url = str(aioclient_mock.mock_calls[-1][1])
    assert "query=glass%20garden" in url and "language=fr" in url
    assert aioclient_mock.mock_calls[-1][3]["X-Api-Key"] == "secret"
    # Seerr refuses reserved characters that are not encoded.
    await client.search("What's Up: A/B & C?", "en")
    assert aioclient_mock.mock_calls[-1][1].raw_query_string == (
        "query=What%27s%20Up%3A%20A%2FB%20%26%20C%3F&page=1&language=en"
    )
    calls = aioclient_mock.call_count
    await client.details("movie", 603)
    await client.details("movie", 603)
    assert aioclient_mock.call_count == calls + 1  # cached
    client.forget("movie", 603)
    await client.details("movie", 603)
    assert aioclient_mock.call_count == calls + 2
    trending = await client.discover("trending")
    assert [t["type"] for t in trending] == ["tv"]
    recent = await client.recently_added()
    assert recent[0]["title"] == "Glass Garden" and recent[0]["status"] == "available"
    servers = await client.services("movie")
    assert servers[0]["profiles"] == [{"id": 4, "name": "HD-1080p"}] and servers[0]["folders"][0]["path"] == "/movies"
    assert [u["name"] for u in await client.users()] == ["Admin", "Sam"]


async def test_request_body(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    result = await client.create_request({"mediaType": "tv", "mediaId": 1399, "seasons": [2], "userId": 3})
    assert result == {"id": 99, "status": "pending"}
    call = next(c for c in aioclient_mock.mock_calls if c[0] == "POST")
    assert str(call[1]) == f"{API}/request"
    assert call[2] == {"mediaType": "tv", "mediaId": 1399, "seasons": [2], "userId": 3}


async def test_requests_status(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    items = await client.requests()
    assert [(r["id"], r["status"], r["title"], r["user"]) for r in items] == [
        (42, "pending", "North Line", "Sam"),
        (7, "available", "Glass Garden", "Alex"),
    ]
    assert items[0]["seasons"] == [2]


async def test_requests_status_4k(hass: HomeAssistant, aioclient_mock) -> None:
    requests_4k = {
        "results": [
            {
                "id": 10,
                "status": 2,
                "is4k": True,
                "type": "movie",
                "media": {"tmdbId": 603, "mediaType": "movie", "status": 5, "status4k": 3},
                "requestedBy": {"displayName": "Sam"},
            },
            {
                "id": 11,
                "status": 2,
                "is4k": True,
                "type": "movie",
                "media": {"tmdbId": 603, "mediaType": "movie", "status": 5, "status4k": 5},
                "requestedBy": {"displayName": "Sam"},
            },
            {
                "id": 12,
                "status": 2,
                "is4k": True,
                "type": "movie",
                "media": {"tmdbId": 603, "mediaType": "movie", "status": 5},
                "requestedBy": {"displayName": "Sam"},
            },
        ]
    }
    mock_seerr(aioclient_mock, **{"/request": requests_4k})
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    items = await client.requests()
    assert [(r["id"], r["status"], r["is4k"]) for r in items] == [
        (10, "processing", True),
        (11, "available", True),
        (12, "approved", True),
    ]


def test_available_media_links() -> None:
    url = "https://emby.example/web/index.html#!/item?id=7"

    def details(**info):
        return details_of("movie", {"mediaInfo": info})

    assert details(status=5, mediaUrl=url)["media_url"] == url
    assert details(status=5, mediaUrl4k=url)["media_url"] == url
    assert details(status=3, status4k=5, mediaUrl4k=url)["status"] == "available"
    assert details(status=3, status4k=5, mediaUrl4k=url)["media_url"] == url
    assert details(status=3, mediaUrl=url)["media_url"] is None
    for invalid in ("javascript:void(0)", "http://", "https://user:pass@example.org", "https://["):
        assert details(status=5, mediaUrl=invalid)["media_url"] is None


async def test_cache_coalesces_concurrent_details(hass: HomeAssistant, aioclient_mock) -> None:
    mock_seerr(aioclient_mock)
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    first, second = await asyncio.gather(client.details("movie", 603), client.details("movie", 603))
    assert first == second
    movie_calls = [c for c in aioclient_mock.mock_calls if c[0] == "GET" and c[1].path == "/api/v1/movie/603"]
    assert len(movie_calls) == 1


async def test_forget_during_a_read_is_not_cached(hass: HomeAssistant) -> None:
    """A title forgotten while its details are being read is read again next time."""
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    key, release, reads = "details:movie:603:en", asyncio.Event(), []

    async def fetch() -> int:
        reads.append(1)
        await release.wait()
        return len(reads)

    first = asyncio.ensure_future(client._cached(key, 60, fetch))
    await asyncio.sleep(0)
    client.forget("movie", 603)
    release.set()
    await first
    await client._cached(key, 60, fetch)
    assert len(reads) == 2


async def test_completed_requests(hass: HomeAssistant, aioclient_mock) -> None:
    def asked(rid: int, media: dict) -> dict:
        return {"id": rid, "status": 5, "type": "movie", "media": {"tmdbId": 603, "mediaType": "movie", **media}}

    found = [asked(1, {"status": 5}), asked(2, {"status": 4}), asked(3, {"status": 7})]
    mock_seerr(aioclient_mock, **{"/request": {"results": found}})
    items = await SeerrClient(async_get_clientsession(hass), URL, "secret").requests()
    # Everything asked is there; the last one was removed from the server since.
    assert [r["status"] for r in items] == ["available", "available", "completed"]


async def test_refusals_and_unexpected_answers(hass: HomeAssistant, aioclient_mock) -> None:
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    aioclient_mock.post(f"{API}/request", status=403, json={"message": "Movie Quota exceeded."})
    with pytest.raises(SeerrAuthError, match=r"^Movie Quota exceeded\. \(HTTP 403\)$"):
        await client.create_request({"mediaType": "movie", "mediaId": 603})
    aioclient_mock.get(f"{API}/request/count", status=502, text="<html>Bad gateway</html>")
    with pytest.raises(SeerrError, match=r"^HTTP 502$"):
        await client.request_count()
    aioclient_mock.get(f"{API}/status", text="<html>Sign in</html>")  # a proxy's page
    with pytest.raises(SeerrError, match="not JSON"):
        await client.status()


async def test_redirects_keep_the_key(hass: HomeAssistant, aioclient_mock) -> None:
    """The API key follows a redirect to Seerr itself or its https version, never to another server."""
    client = SeerrClient(async_get_clientsession(hass), URL, "secret")
    path = "/api/v1/status"
    aioclient_mock.get(f"{URL}{path}", status=301, headers={"Location": f"https://seerr.test{path}"})
    aioclient_mock.get(f"https://seerr.test{path}", json={"version": "3.0.0"})
    assert (await client.status())["version"] == "3.0.0"
    for target in ("https://elsewhere.test/x", "http://seerr.test:81/x", "//elsewhere.test/x"):
        aioclient_mock.clear_requests()
        aioclient_mock.get(f"{URL}{path}", status=302, headers={"Location": target})
        with pytest.raises(SeerrError, match="another server"):
            await client.status()
        assert aioclient_mock.call_count == 1
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}{path}", status=302, headers={"Location": path})
    with pytest.raises(SeerrError, match="too many"):
        await client.status()
    # A change is not turned into a read.
    aioclient_mock.post(f"{URL}/api/v1/request/1/approve", status=302, headers={"Location": "/x"})
    with pytest.raises(SeerrError, match="final address"):
        await client.approve(1)
