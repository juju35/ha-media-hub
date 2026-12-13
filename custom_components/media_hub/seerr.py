"""A small client of Seerr's API (Overseerr, Jellyseerr and Seerr share it): search, discover, details, requests.

Every call sends the API key (Seerr → Settings → General → API Key) in the X-Api-Key header. The titles' metadata comes
from TMDB through Seerr, in the language asked for.
"""

from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from typing import Any
from urllib.parse import quote

import aiohttp

from .const import (
    DETAILS_CACHE_SIZE,
    DETAILS_TTL,
    DISCOVER,
    DISCOVER_TTL,
    MEDIA_STATUS,
    REQUEST_STATUS,
    REQUESTS_TAKE,
    SEARCH_MAX,
)

TIMEOUT = aiohttp.ClientTimeout(total=15)


class SeerrError(Exception):
    """Seerr could not be reached or answered with an error."""


class SeerrAuthError(SeerrError):
    """The API key was refused."""


def normalize_url(url: str) -> str:
    """The base URL as typed, without a trailing slash nor the /api/v1 suffix."""
    url = str(url or "").strip().rstrip("/")
    url = url.removesuffix("/api/v1")
    if url and "://" not in url:
        url = f"http://{url}"
    return url


def lang_of(language: str | None) -> str:
    """A language Seerr passes to TMDB: "fr", "pt-PT" (Serbian in Latin script is plain "sr")."""
    raw = str(language or "en")
    if raw == "sr-Latn":
        return "sr"
    return raw if len(raw) <= 5 else raw[:2]


def _year(item: dict[str, Any]) -> int | None:
    date = item.get("releaseDate") or item.get("firstAirDate") or ""
    return int(date[:4]) if len(date) >= 4 and date[:4].isdigit() else None


def title_of(item: dict[str, Any]) -> dict[str, Any]:
    """A search or discover result, as the panel shows it (people are left out by the caller)."""
    info = item.get("mediaInfo") or {}
    return {
        "id": item.get("id"),
        "type": item.get("mediaType") or ("tv" if "firstAirDate" in item or "name" in item else "movie"),
        "title": item.get("title") or item.get("name") or "",
        "year": _year(item),
        "poster": item.get("posterPath"),
        "backdrop": item.get("backdropPath"),
        "overview": item.get("overview") or "",
        "rating": round(float(item["voteAverage"]), 1) if item.get("voteAverage") else None,
        "status": MEDIA_STATUS.get(info.get("status"), "unknown") if info else "unknown",
    }


def details_of(media_type: str, data: dict[str, Any]) -> dict[str, Any]:
    """A title's page: the result's fields, plus genres, cast, trailer, runtime and seasons."""
    out = title_of({**data, "mediaType": media_type})
    # A link the panel opens: http(s) only.
    videos = [
        v
        for v in data.get("relatedVideos") or []
        if v.get("type") == "Trailer" and str(v.get("url") or "").lower().startswith(("https://", "http://"))
    ]
    info = data.get("mediaInfo") or {}
    season_status = {
        s.get("seasonNumber"): MEDIA_STATUS.get(s.get("status"), "unknown") for s in info.get("seasons") or []
    }
    out.update(
        {
            "genres": [g.get("name") for g in data.get("genres") or [] if g.get("name")],
            "cast": [
                {"name": c.get("name"), "character": c.get("character") or "", "photo": c.get("profilePath")}
                for c in (data.get("credits") or {}).get("cast", [])[:12]
                if c.get("name")
            ],
            "trailer": videos[0]["url"] if videos else None,
            "runtime": data.get("runtime") or (data.get("episodeRunTime") or [None])[0],
            "tagline": data.get("tagline") or "",
            "seasons": [
                {
                    "number": s.get("seasonNumber"),
                    "name": s.get("name") or "",
                    "episodes": s.get("episodeCount") or 0,
                    "status": season_status.get(s.get("seasonNumber"), "unknown"),
                }
                for s in data.get("seasons") or []
                if s.get("seasonNumber")  # season 0: the specials, never requested
            ],
            "requested": [r.get("id") for r in info.get("requests") or [] if r.get("id") is not None],
        }
    )
    return out


class SeerrClient:
    """Seerr's API with a small cache for the slow-changing answers (discover lists, titles' details)."""

    def __init__(self, session: aiohttp.ClientSession, url: str, api_key: str, verify_ssl: bool = True) -> None:
        self._session = session
        self.url = normalize_url(url)
        self._key = api_key
        self._ssl = None if verify_ssl else False
        self._cache: OrderedDict[str, tuple[float, Any]] = OrderedDict()

    async def _call(self, method: str, path: str, *, params: dict[str, Any] | None = None, json: Any = None) -> Any:
        try:
            async with self._session.request(
                method,
                f"{self.url}/api/v1{path}",
                params=params,
                json=json,
                headers={"X-Api-Key": self._key, "Accept": "application/json"},
                ssl=self._ssl,
                timeout=TIMEOUT,
            ) as resp:
                if resp.status in (401, 403):
                    raise SeerrAuthError(f"HTTP {resp.status}")
                if resp.status >= 400:
                    text = (await resp.text())[:200]
                    raise SeerrError(f"HTTP {resp.status}: {text}")
                if resp.status == 204:
                    return None
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise SeerrError(str(err) or type(err).__name__) from err

    async def _cached(self, key: str, ttl: float, fetch: Any) -> Any:
        now = time.monotonic()
        hit = self._cache.get(key)
        if hit and now - hit[0] < ttl:
            self._cache.move_to_end(key)
            return hit[1]
        value = await fetch()
        self._cache[key] = (now, value)
        self._cache.move_to_end(key)
        while len(self._cache) > DETAILS_CACHE_SIZE:
            self._cache.popitem(last=False)
        return value

    def forget(self, media_type: str, tmdb_id: int) -> None:
        """A title requested: its details (availability) are read again next time."""
        for key in [k for k in self._cache if k.startswith(f"details:{media_type}:{tmdb_id}:")]:
            self._cache.pop(key, None)

    async def status(self) -> dict[str, Any]:
        return await self._call("GET", "/status")

    async def check(self) -> dict[str, Any]:
        """The key is right: the status and the key's own user (an API key is an administrator's)."""
        status = await self.status()
        await self._call("GET", "/auth/me")
        return status

    async def search(self, query: str, language: str | None = None) -> list[dict[str, Any]]:
        # Seerr wants the query encoded as encodeURIComponent does (a space as %20, never "+").
        path = f"/search?query={quote(query, safe='')}&page=1&language={quote(lang_of(language))}"
        data = await self._call("GET", path)
        results = [title_of(r) for r in (data or {}).get("results", []) if r.get("mediaType") in ("movie", "tv")]
        return results[:SEARCH_MAX]

    async def discover(self, kind: str, language: str | None = None) -> list[dict[str, Any]]:
        path = DISCOVER[kind]
        lang = lang_of(language)

        async def fetch() -> list[dict[str, Any]]:
            data = await self._call("GET", path, params={"page": 1, "language": lang})
            default = "tv" if kind == "tv" else "movie"
            return [
                title_of({"mediaType": default, **r})
                for r in (data or {}).get("results", [])
                if r.get("mediaType", default) in ("movie", "tv")
            ]

        return await self._cached(f"discover:{kind}:{lang}", DISCOVER_TTL, fetch)

    async def details(self, media_type: str, tmdb_id: int, language: str | None = None) -> dict[str, Any]:
        lang = lang_of(language)

        async def fetch() -> dict[str, Any]:
            data = await self._call("GET", f"/{media_type}/{int(tmdb_id)}", params={"language": lang})
            return details_of(media_type, data or {})

        return await self._cached(f"details:{media_type}:{int(tmdb_id)}:{lang}", DETAILS_TTL, fetch)

    async def recently_added(self, language: str | None = None, take: int = 20) -> list[dict[str, Any]]:
        """The titles last made available, newest first, with their details."""
        data = await self._call(
            "GET", "/media", params={"filter": "allavailable", "take": take, "skip": 0, "sort": "mediaAdded"}
        )
        media = [
            m for m in (data or {}).get("results", []) if m.get("tmdbId") and m.get("mediaType") in ("movie", "tv")
        ]
        found = await asyncio.gather(
            *(self.details(m["mediaType"], m["tmdbId"], language) for m in media), return_exceptions=True
        )
        return [
            {**d, "status": "available", "added": m.get("mediaAddedAt")}
            for m, d in zip(media, found, strict=True)
            if isinstance(d, dict)
        ]

    async def requests(self, language: str | None = None) -> list[dict[str, Any]]:
        """The last requests, with their title (from the details), who asked and their status."""
        data = await self._call(
            "GET", "/request", params={"take": REQUESTS_TAKE, "skip": 0, "filter": "all", "sort": "added"}
        )
        items = (data or {}).get("results", [])

        async def one(req: dict[str, Any]) -> dict[str, Any]:
            media = req.get("media") or {}
            media_type = media.get("mediaType") or req.get("type") or "movie"
            info: dict[str, Any] = {}
            if media.get("tmdbId"):
                try:
                    info = await self.details(media_type, media["tmdbId"], language)
                except SeerrError:
                    info = {}
            status = REQUEST_STATUS.get(req.get("status"), "pending")
            if status == "approved" and MEDIA_STATUS.get(media.get("status")) == "available":
                status = "available"
            elif status == "approved" and MEDIA_STATUS.get(media.get("status")) in ("processing", "partial"):
                status = "processing"
            return {
                "id": req.get("id"),
                "status": status,
                "type": media_type,
                "tmdb_id": media.get("tmdbId"),
                "title": info.get("title") or "",
                "year": info.get("year"),
                "poster": info.get("poster"),
                "is4k": bool(req.get("is4k")),
                "seasons": [s.get("seasonNumber") for s in req.get("seasons") or [] if s.get("seasonNumber")],
                "user": ((req.get("requestedBy") or {}).get("displayName") or ""),
                "created": req.get("createdAt"),
            }

        return list(await asyncio.gather(*(one(r) for r in items)))

    async def request_count(self) -> dict[str, int]:
        data = await self._call("GET", "/request/count")
        return {k: int(v) for k, v in (data or {}).items() if isinstance(v, int | float)}

    async def approve(self, request_id: int) -> None:
        await self._call("POST", f"/request/{int(request_id)}/approve")

    async def decline(self, request_id: int) -> None:
        await self._call("POST", f"/request/{int(request_id)}/decline")

    async def create_request(self, body: dict[str, Any]) -> dict[str, Any]:
        result = await self._call("POST", "/request", json=body)
        self.forget(body["mediaType"], body["mediaId"])
        return {"id": (result or {}).get("id"), "status": REQUEST_STATUS.get((result or {}).get("status"), "pending")}

    async def services(self, media_type: str) -> list[dict[str, Any]]:
        """The Radarr (films) or Sonarr (series) servers Seerr sends to, with their profiles and root folders."""
        kind = "radarr" if media_type == "movie" else "sonarr"

        async def fetch() -> list[dict[str, Any]]:
            servers = await self._call("GET", f"/service/{kind}") or []

            async def one(server: dict[str, Any]) -> dict[str, Any]:
                try:
                    data = await self._call("GET", f"/service/{kind}/{int(server['id'])}") or {}
                except SeerrError:
                    data = {}
                return {
                    "id": server.get("id"),
                    "name": server.get("name") or kind.capitalize(),
                    "is4k": bool(server.get("is4k")),
                    "default": bool(server.get("isDefault")),
                    "profile": server.get("activeProfileId"),
                    "folder": server.get("activeDirectory"),
                    "profiles": [{"id": p.get("id"), "name": p.get("name")} for p in data.get("profiles") or []],
                    "folders": [
                        {"path": f.get("path"), "free": f.get("freeSpace")} for f in data.get("rootFolders") or []
                    ],
                }

            return list(await asyncio.gather(*(one(s) for s in servers if s.get("id") is not None)))

        return await self._cached(f"services:{kind}", DISCOVER_TTL, fetch)

    async def users(self) -> list[dict[str, Any]]:
        data = await self._call("GET", "/user", params={"take": 200, "skip": 0, "sort": "displayname"})
        return [
            {"id": u.get("id"), "name": u.get("displayName") or u.get("username") or u.get("email") or str(u.get("id"))}
            for u in (data or {}).get("results", [])
            if u.get("id") is not None
        ]
