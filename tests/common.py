"""Shared helpers: a Seerr answering with canned data (aioclient_mock), and a loaded Media Hub."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.media_hub.const import CONF_SEERR_KEY, CONF_SEERR_URL, DOMAIN

URL = "http://seerr.test:5055"
API = f"{URL}/api/v1"

MOVIE = {
    "id": 603,
    "title": "Glass Garden",
    "overview": "A gardener finds a door.",
    "posterPath": "/abcdef123.jpg",
    "releaseDate": "2025-04-02",
    "voteAverage": 7.43,
    "runtime": 112,
    "genres": [{"id": 18, "name": "Drama"}],
    "credits": {
        "cast": [{"id": 7, "name": "Robin Vale", "character": "Ivy", "profilePath": "/robin123.jpg"}],
        "crew": [
            {"id": 21, "name": "Ada Finch", "job": "Director"},
            {"id": 21, "name": "Ada Finch", "job": "Director"},
            {"id": 22, "name": "Leo Marsh", "job": "Producer"},
        ],
    },
    "relatedVideos": [{"type": "Trailer", "url": "https://www.youtube.com/watch?v=xyz", "site": "YouTube"}],
    "mediaInfo": {"id": 31, "status": 5, "requests": [{"id": 7}]},
    "releases": {"results": [{"iso_3166_1": "US", "release_dates": [{"certification": "PG-13"}]}]},
}
SERIES = {
    "id": 1399,
    "name": "North Line",
    "firstAirDate": "2024-09-10",
    "createdBy": [{"id": 23, "name": "Mia Rowe", "profilePath": "/mia1234.jpg"}, {"id": 24, "name": ""}],
    "posterPath": "/north12345.jpg",
    "seasons": [
        {"seasonNumber": 0, "name": "Specials", "episodeCount": 2},
        {"seasonNumber": 1, "name": "Season 1", "episodeCount": 8},
        {"seasonNumber": 2, "name": "Season 2", "episodeCount": 8},
    ],
    "mediaInfo": {"id": 32, "status": 4, "seasons": [{"seasonNumber": 1, "status": 5}]},
    "contentRatings": {"results": [{"iso_3166_1": "US", "rating": "TV-MA"}]},
}
ROBIN = {
    "id": 7,
    "mediaType": "person",
    "name": "Robin Vale",
    "profilePath": "/robin123.jpg",
    "adult": False,
    "knownFor": [{"title": "Glass Garden"}, {"title": "Hidden", "adult": True}, {"name": "North Line"}],
}
ISSUES = {
    "results": [
        {
            "id": 5,
            "issueType": 2,
            "status": 1,
            "media": {"tmdbId": 603, "mediaType": "movie"},
            "createdBy": {"displayName": "Admin"},
            "comments": [{"message": "No sound after 10 minutes"}],
            "createdAt": "2026-12-12T20:00:00.000Z",
        }
    ]
}
REQUESTS = {
    "results": [
        {
            "id": 42,
            "status": 1,
            "type": "tv",
            "createdAt": "2026-12-12T18:00:00.000Z",
            "media": {"tmdbId": 1399, "mediaType": "tv", "status": 2},
            "requestedBy": {"displayName": "Sam", "id": 3},
            "seasons": [{"seasonNumber": 2}],
        },
        {
            "id": 7,
            "status": 2,
            "type": "movie",
            "media": {"tmdbId": 603, "mediaType": "movie", "status": 5},
            "requestedBy": {"displayName": "Alex"},
        },
    ]
}


def mock_seerr(aioclient_mock: AiohttpClientMocker, **over: Any) -> None:
    """Every endpoint Media Hub reads, with canned answers (`over`: path → answer)."""
    answers: dict[str, Any] = {
        "/status": {"version": "2.7.3"},
        "/auth/me": {"id": 1, "displayName": "Admin"},
        "/request/count": {"total": 2, "pending": 1, "approved": 1},
        "/request": REQUESTS,
        "/movie/603": MOVIE,
        "/tv/1399": SERIES,
        "/media": {"results": [{"tmdbId": 603, "mediaType": "movie", "mediaAddedAt": "2026-12-10T10:00:00Z"}]},
        "/discover/trending": {"results": [{**SERIES, "mediaType": "tv"}, {"mediaType": "person", "name": "X"}]},
        "/discover/movies": {"results": [MOVIE]},
        "/discover/tv": {"results": [SERIES]},
        "/discover/movies/upcoming": {"results": []},
        "/search": {"results": [{**MOVIE, "mediaType": "movie"}, {"mediaType": "person", "name": "Robin"}, ROBIN]},
        "/service/radarr": [{"id": 0, "name": "Radarr", "isDefault": True, "activeProfileId": 4}],
        "/service/radarr/0": {"profiles": [{"id": 4, "name": "HD-1080p"}], "rootFolders": [{"path": "/movies"}]},
        "/user": {"results": [{"id": 1, "displayName": "Admin"}, {"id": 3, "displayName": "Sam"}]},
        "/user/3/quota": {"movie": {"limit": 5, "days": 7, "used": 2, "remaining": 3, "restricted": False}, "tv": {}},
        "/issue": ISSUES,
        "/movie/603/recommendations": {"results": [{**SERIES, "mediaType": "tv"}]},
        "/collection/10": {
            "id": 10,
            "name": "Garden Saga",
            "parts": [
                {"id": 604, "title": "Garden Dawn", "releaseDate": "2023-05-01"},
                {"id": 603, "title": "Glass Garden", "releaseDate": "2025-04-02"},
                {"id": 605, "title": "Restricted Part", "adult": True, "releaseDate": "2024-01-01"},
            ],
        },
        "/tv/1399/recommendations": {"results": []},
        "/tv/1399/similar": {"results": [{**MOVIE, "mediaType": "movie"}]},
        "/person/7": {"name": "Robin Vale", "profilePath": "/robin123.jpg", "biography": "Actor."},
        "/person/7/combined_credits": {
            "cast": [
                {**MOVIE, "mediaType": "movie", "character": "Ivy", "popularity": 9},
                {**SERIES, "mediaType": "tv"},
            ]
        },
        "/genres/movie": [{"id": 18, "name": "Drama"}],
        "/watchproviders/movies": [{"id": 8, "name": "Netflix", "logoPath": "/netflix12.jpg", "displayPriority": 1}],
        **over,
    }
    for path, answer in answers.items():
        aioclient_mock.get(f"{API}{path}", json=answer)
    aioclient_mock.post(f"{API}/request", json={"id": 99, "status": 1})
    aioclient_mock.post(f"{API}/request/42/approve", json={})
    aioclient_mock.post(f"{API}/request/42/decline", json={})
    aioclient_mock.post(f"{API}/request/42/retry", json={})
    aioclient_mock.delete(f"{API}/request/42", json={})
    aioclient_mock.put(f"{API}/request/42", json={})
    aioclient_mock.post(f"{API}/issue", json={"id": 6})
    aioclient_mock.post(f"{API}/issue/5/resolved", json={})


async def setup_hub(hass: HomeAssistant, seerr: bool = True, options: dict[str, Any] | None = None) -> MockConfigEntry:
    data = {CONF_SEERR_URL: URL, CONF_SEERR_KEY: "secret"} if seerr else {CONF_SEERR_URL: "", CONF_SEERR_KEY: ""}
    entry = MockConfigEntry(domain=DOMAIN, title="Media Hub", data=data, options=options or {})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
