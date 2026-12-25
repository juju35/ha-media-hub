"""A small client of Seerr's API (Overseerr, Jellyseerr and Seerr share it): search, discover, details, requests.

Every call sends the API key (Seerr → Settings → General → API Key) in the X-Api-Key header. The titles' metadata comes
from TMDB through Seerr, in the language asked for.
"""

from __future__ import annotations

import asyncio
import time
from collections import OrderedDict
from typing import Any
from urllib.parse import quote, urlsplit

import aiohttp
from homeassistant.util.json import json_loads
from yarl import URL

from .const import (
    CAROUSEL_SIZE,
    CAST_MAX,
    DETAILS_CACHE_SIZE,
    DETAILS_TTL,
    DISCOVER,
    DISCOVER_TTL,
    ISSUE_STATUS,
    ISSUE_TYPES,
    LISTS_TTL,
    MAKERS_MAX,
    MEDIA_STATUS,
    PEOPLE_MAX,
    QUOTA_TTL,
    REQUEST_STATUS,
    REQUESTS_TAKE,
    SEARCH_MAX,
)

DETAILS_CONCURRENCY = 8
REDIRECTS = (301, 302, 303, 307, 308)
MAX_REDIRECTS = 5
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


async def _reason(resp: aiohttp.ClientResponse) -> str:
    """Why Seerr refused, in its own words ("Movie Quota exceeded. (HTTP 403)"), else the HTTP status alone."""
    code = f"HTTP {resp.status}"
    try:
        body = json_loads(await resp.text())
    except (aiohttp.ClientError, TimeoutError, ValueError):
        return code
    text = (body.get("message") or body.get("error")) if isinstance(body, dict) else None
    return f"{text[:200]} ({code})" if isinstance(text, str) and text else code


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
        "status": "available" if info.get("status4k") == 5 else MEDIA_STATUS.get(info.get("status"), "unknown"),
    }


def certifications_of(data: dict[str, Any]) -> dict[str, str]:
    """A title's age ratings by country: a film's release certifications, a series' content ratings."""
    out: dict[str, str] = {}
    for country in (data.get("releases") or {}).get("results") or []:
        certs = [d.get("certification") for d in country.get("release_dates") or [] if d.get("certification")]
        if certs and country.get("iso_3166_1"):
            out[country["iso_3166_1"]] = certs[0]
    for rating in (data.get("contentRatings") or {}).get("results") or []:
        if rating.get("rating") and rating.get("iso_3166_1"):
            out[rating["iso_3166_1"]] = rating["rating"]
    return out


def _play_ids(info: dict[str, Any]) -> dict[str, str]:
    """Server item identifiers for available editions, preferring the standard edition."""
    ids = {}
    for suffix in ("", "4k"):
        if info.get("status" + suffix) != 5:
            continue
        for platform, field in (("plex", "ratingKey"), ("jellyfin", "jellyfinMediaId")):
            value = str(info.get(field + suffix) or "").strip()
            if value and (platform != "plex" or (value.isdecimal() and len(value) < 20)):
                ids.setdefault(platform, value)
    return ids


def _media_url(info: dict[str, Any]) -> str | None:
    """Only direct web links for available editions, preferring the standard one."""
    for suffix in ("", "4k"):
        url = info.get("mediaUrl" + suffix)
        if not isinstance(url, str) or not url or any(c.isspace() for c in url):
            continue
        if info.get("status" + suffix, info.get("status")) != 5:
            continue
        try:
            parts = urlsplit(url)
            if parts.scheme in ("https", "http") and parts.hostname and parts.username is None:
                return url
        except ValueError:
            continue
    return None


def makers_of(media_type: str, data: dict[str, Any]) -> list[dict[str, Any]]:
    """Who made a title: a film's directors, a series' creators."""
    if media_type == "tv":
        people = data.get("createdBy") or []
    else:
        people = [c for c in (data.get("credits") or {}).get("crew") or [] if c.get("job") == "Director"]
    found = {p.get("id") or p["name"]: {"id": p.get("id"), "name": p["name"]} for p in people if p.get("name")}
    return list(found.values())[:MAKERS_MAX]


def person_of(item: dict[str, Any]) -> dict[str, Any]:
    """A person found by a search, with the titles they are known for."""
    known = [k.get("title") or k.get("name") for k in item.get("knownFor") or [] if not k.get("adult")]
    return {
        "id": item["id"],
        "name": item["name"],
        "photo": item.get("profilePath"),
        "known_for": [k for k in known if k][:2],
    }


def details_of(media_type: str, data: dict[str, Any]) -> dict[str, Any]:
    """A title's page: the result's fields, plus genres, makers, cast, trailer, runtime and seasons."""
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
            "genres": [{"id": g.get("id"), "name": g["name"]} for g in data.get("genres") or [] if g.get("name")],
            "makers": makers_of(media_type, data),
            "cast": [
                {
                    "id": c.get("id"),
                    "name": c.get("name"),
                    "character": c.get("character") or "",
                    "photo": c.get("profilePath"),
                }
                for c in (data.get("credits") or {}).get("cast", [])[:CAST_MAX]
                if c.get("name")
            ],
            "media_url": _media_url(info),
            "play_ids": _play_ids(info),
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
            # Seerr's own id of the title (an issue is reported against it), once Seerr knows the title.
            "media_id": info.get("id"),
            "certifications": certifications_of(data),
            "adult": bool(data.get("adult")),
            "collection": (
                {"id": col["id"], "name": col.get("name") or ""}
                if isinstance(col := data.get("collection"), dict) and col.get("id")
                else None
            ),
        }
    )
    return out


def issue_of(issue: dict[str, Any], info: dict[str, Any]) -> dict[str, Any]:
    """An issue, with its title (from the details), its type, who reported it and its first message."""
    media = issue.get("media") or {}
    comments = issue.get("comments") or []
    return {
        "id": issue.get("id"),
        "type": ISSUE_TYPES.get(issue.get("issueType"), "other"),
        "status": ISSUE_STATUS.get(issue.get("status"), "open"),
        "media_type": media.get("mediaType"),
        "tmdb_id": media.get("tmdbId"),
        "title": info.get("title") or "",
        "poster": info.get("poster"),
        "season": issue.get("problemSeason") or None,
        "episode": issue.get("problemEpisode") or None,
        "message": (comments[0].get("message") if comments else "") or "",
        "user": (issue.get("createdBy") or {}).get("displayName") or "",
        "created": issue.get("createdAt"),
    }


def _redirect(method: str, url: URL, resp: aiohttp.ClientResponse) -> URL:
    """Where Seerr's address redirects to: itself, or its https version. The API key goes nowhere else (aiohttp would
    send it along to any host), and a change is only sent again as it is (307, 308)."""
    try:
        target = url.join(URL(resp.headers.get("Location", ""), encoded=True))
    except ValueError as err:
        raise SeerrError("Seerr's address redirects to an invalid address") from err
    same = target.origin() == url.origin() if target.host else False
    if not same and not (target.host == url.host and target.scheme == "https"):
        raise SeerrError("Seerr's address redirects to another server: set its final address in the options")
    if method != "GET" and resp.status not in (307, 308):
        raise SeerrError("Seerr's address redirects: set its final address in the options")
    return target


class SeerrClient:
    """Seerr's API with a small cache for the slow-changing answers (discover lists, titles' details)."""

    def __init__(self, session: aiohttp.ClientSession, url: str, api_key: str, verify_ssl: bool = True) -> None:
        self._session = session
        self.url = normalize_url(url)
        self._key = api_key
        self._ssl = None if verify_ssl else False
        self._cache: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._sem = asyncio.Semaphore(DETAILS_CONCURRENCY)
        self._inflight: dict[str, asyncio.Task[Any]] = {}

    async def _call(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        query: str | None = None,
        json: Any = None,
        as_user: int | None = None,
    ) -> Any:
        """Seerr's answer. `query` is a query string already encoded, sent as it is; `as_user`, the Seerr account the
        call is made as (else the API key's, Seerr's administrator)."""
        headers = {"X-Api-Key": self._key, "Accept": "application/json"}
        if as_user is not None:
            headers["X-API-User"] = str(int(as_user))
        try:
            url = URL(f"{self.url}/api/v1{path}")
            if query is not None:
                url = URL(f"{url}?{query}", encoded=True)
            for _ in range(MAX_REDIRECTS + 1):
                async with self._session.request(
                    method,
                    url,
                    params=params,
                    json=json,
                    headers=headers,
                    ssl=self._ssl,
                    timeout=TIMEOUT,
                    allow_redirects=False,
                ) as resp:
                    if resp.status in REDIRECTS:
                        url, params = _redirect(method, url, resp), None  # the target carries its own query
                        continue
                    if resp.status >= 400:
                        refused = resp.status in (401, 403)
                        raise (SeerrAuthError if refused else SeerrError)(await _reason(resp))
                    if resp.status == 204:
                        return None
                    return await resp.json(content_type=None)
            raise SeerrError("Seerr's address redirects too many times")
        except (aiohttp.ClientError, TimeoutError) as err:
            raise SeerrError(str(err) or type(err).__name__) from err
        except ValueError as err:  # not JSON: a proxy's sign-in page, another server at this address
            raise SeerrError("The answer is not Seerr's (not JSON)") from err

    async def _cached(self, key: str, ttl: float, fetch: Any) -> Any:
        now = time.monotonic()
        hit = self._cache.get(key)
        if hit and now - hit[0] < ttl:
            self._cache.move_to_end(key)
            return hit[1]
        if (pending := self._inflight.get(key)) is not None:
            return await asyncio.shield(pending)
        task = asyncio.ensure_future(fetch())
        self._inflight[key] = task
        try:
            value = await asyncio.shield(task)
        finally:
            current = self._inflight.get(key) is task
            if current:
                self._inflight.pop(key, None)
        if not current:
            return value  # forgotten while it was read: possibly outdated, not kept
        self._cache[key] = (time.monotonic(), value)
        self._cache.move_to_end(key)
        while len(self._cache) > DETAILS_CACHE_SIZE:
            self._cache.popitem(last=False)
        return value

    def forget(self, media_type: str, tmdb_id: int) -> None:
        """A title requested: its details (availability) are read again next time."""
        for key in [k for k in self._cache if k.startswith(f"details:{media_type}:{tmdb_id}:")]:
            self._cache.pop(key, None)
        for key in [k for k in self._inflight if k.startswith(f"details:{media_type}:{tmdb_id}:")]:
            self._inflight.pop(key, None)

    async def status(self) -> dict[str, Any]:
        return await self._call("GET", "/status")

    async def check(self) -> dict[str, Any]:
        """The key is right: the status and the key's own user (an API key is an administrator's)."""
        status = await self.status()
        await self._call("GET", "/auth/me")
        return status

    async def search(
        self, query: str, language: str | None = None
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The titles and the people a search finds."""
        # Seerr refuses (HTTP 400) a query with a reserved character left as it is: a space is %20, never "+", and
        # ":" or "'" stay encoded, which yarl would undo by itself.
        encoded = f"query={quote(query, safe='')}&page=1&language={quote(lang_of(language), safe='')}"
        data = await self._call("GET", "/search", query=encoded)
        found = (data or {}).get("results", [])
        titles = [title_of(r) for r in found if r.get("mediaType") in ("movie", "tv")]
        people = [
            person_of(r)
            for r in found
            if r.get("mediaType") == "person" and r.get("id") and r.get("name") and not r.get("adult")
        ]
        return titles[:SEARCH_MAX], people[:PEOPLE_MAX]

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
            async with self._sem:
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
            {**d, "play_ids": {}, "media_url": None, "status": "available", "added": m.get("mediaAddedAt")}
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
            is4k = bool(req.get("is4k"))
            status = REQUEST_STATUS.get(req.get("status"), "pending")
            media_status = MEDIA_STATUS.get(media.get("status4k" if is4k else "status"))
            if status == "approved" and media_status == "available":
                status = "available"
            elif status == "approved" and media_status in ("processing", "partial"):
                status = "processing"
            elif status == "completed" and media_status != "deleted":
                # Seerr closes a request once everything asked is there ("completed" stays for a title removed since).
                status = "available"
            return {
                "id": req.get("id"),
                "status": status,
                "type": media_type,
                "tmdb_id": media.get("tmdbId"),
                "title": info.get("title") or "",
                "year": info.get("year"),
                "poster": info.get("poster"),
                "is4k": is4k,
                "seasons": [s.get("seasonNumber") for s in req.get("seasons") or [] if s.get("seasonNumber")],
                "user": ((req.get("requestedBy") or {}).get("displayName") or ""),
                "user_id": (req.get("requestedBy") or {}).get("id"),
                "profile_id": req.get("profileId"),
                "server_id": req.get("serverId"),
                "root_folder": req.get("rootFolder"),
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

    async def create_request(self, body: dict[str, Any], as_user: int | None = None) -> dict[str, Any]:
        result = await self._call("POST", "/request", json=body, as_user=as_user)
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

    async def lists(self, path: str, params: dict[str, Any], default: str, language: str | None) -> list[dict]:
        """A list of titles (a discover list with filters, a title's recommendations), cached a while."""
        return (await self.lists_page(path, params, default, language))[0]

    async def lists_page(
        self, path: str, params: dict[str, Any], default: str, language: str | None
    ) -> tuple[list[dict[str, Any]], int]:
        """A page of a list of titles and the number of pages Seerr has for it."""
        lang = lang_of(language)
        query = {**params, "page": params.get("page", 1), "language": lang}

        async def fetch() -> tuple[list[dict[str, Any]], int]:
            data = await self._call("GET", path, params=query) or {}
            items = [
                title_of({"mediaType": default, **r})
                for r in data.get("results", [])
                if r.get("mediaType", default) in ("movie", "tv") and not r.get("adult")
            ]
            return items, int(data.get("totalPages") or 1)

        key = "list:" + path + ":" + ",".join(f"{k}={v}" for k, v in sorted(query.items()))
        return await self._cached(key, LISTS_TTL, fetch)

    async def related(self, media_type: str, tmdb_id: int, language: str | None) -> list[dict[str, Any]]:
        """Titles like this one: Seerr's recommendations, else its similar titles."""
        for kind in ("recommendations", "similar"):
            try:
                found = await self.lists(f"/{media_type}/{int(tmdb_id)}/{kind}", {}, media_type, language)
            except SeerrError:
                found = []
            if found:
                return found[:CAROUSEL_SIZE]
        return []

    async def collection(self, collection_id: int, language: str | None = None) -> dict[str, Any]:
        """A movie collection (saga): id, name and its films in release order."""
        lang = lang_of(language)

        async def fetch() -> dict[str, Any]:
            data = await self._call("GET", f"/collection/{int(collection_id)}", params={"language": lang}) or {}
            parts = [
                title_of({"mediaType": "movie", **p})
                for p in data.get("parts") or []
                if not p.get("adult") and p.get("id")
            ]
            parts.sort(key=lambda p: (p["year"] is None, p["year"] or 0))
            return {"id": data.get("id") or int(collection_id), "name": data.get("name") or "", "parts": parts}

        return await self._cached(f"collection:{int(collection_id)}:{lang}", DETAILS_TTL, fetch)

    async def person(self, person_id: int, language: str | None) -> dict[str, Any]:
        """A person: name, photo, biography and the titles they played in (or made), most popular first."""
        lang = lang_of(language)

        async def fetch() -> dict[str, Any]:
            info, credits = await asyncio.gather(
                self._call("GET", f"/person/{int(person_id)}", params={"language": lang}),
                self._call("GET", f"/person/{int(person_id)}/combined_credits", params={"language": lang}),
            )
            seen: set[tuple[str, int]] = set()
            titles = []
            items = [*(credits or {}).get("cast", []), *(credits or {}).get("crew", [])]
            items.sort(key=lambda c: -(c.get("popularity") or c.get("voteCount") or 0))
            for c in items:
                key = (c.get("mediaType"), c.get("id"))
                if c.get("mediaType") not in ("movie", "tv") or key in seen or c.get("adult"):
                    continue
                seen.add(key)
                titles.append({**title_of(c), "role": c.get("character") or c.get("job") or ""})
            return {
                "id": person_id,
                "name": (info or {}).get("name") or "",
                "photo": (info or {}).get("profilePath"),
                "biography": (info or {}).get("biography") or "",
                "known_for": (info or {}).get("knownForDepartment") or "",
                "birthday": (info or {}).get("birthday"),
                "titles": titles[:40],
            }

        return await self._cached(f"person:{int(person_id)}:{lang}", DETAILS_TTL, fetch)

    async def genres(self, media_type: str, language: str | None) -> list[dict[str, Any]]:
        lang = lang_of(language)

        async def fetch() -> list[dict[str, Any]]:
            data = await self._call("GET", f"/genres/{media_type}", params={"language": lang})
            return [{"id": g.get("id"), "name": g.get("name")} for g in data or [] if g.get("id") is not None]

        return await self._cached(f"genres:{media_type}:{lang}", DETAILS_TTL, fetch)

    async def providers(self, media_type: str, region: str) -> list[dict[str, Any]]:
        """The streaming platforms of a country (Netflix, Disney+…), the most watched first."""
        kind = "movies" if media_type == "movie" else "tv"

        async def fetch() -> list[dict[str, Any]]:
            data = await self._call("GET", f"/watchproviders/{kind}", params={"watchRegion": region})
            items = sorted(data or [], key=lambda p: p.get("displayPriority") or 999)
            return [{"id": p.get("id"), "name": p.get("name"), "logo": p.get("logoPath")} for p in items[:24]]

        return await self._cached(f"providers:{kind}:{region}", DETAILS_TTL, fetch)

    async def quota(self, user_id: int) -> dict[str, Any]:
        """A Seerr user's request quota: per films and series, the limit, the days, what is left."""

        async def fetch() -> dict[str, Any]:
            data = await self._call("GET", f"/user/{int(user_id)}/quota") or {}
            return {
                kind: {
                    "limit": (data.get(kind) or {}).get("limit"),
                    "days": (data.get(kind) or {}).get("days"),
                    "used": (data.get(kind) or {}).get("used"),
                    "remaining": (data.get(kind) or {}).get("remaining"),
                    "restricted": bool((data.get(kind) or {}).get("restricted")),
                }
                for kind in ("movie", "tv")
            }

        return await self._cached(f"quota:{int(user_id)}", QUOTA_TTL, fetch)

    def forget_quota(self, user_id: int | None) -> None:
        if user_id is not None:
            self._cache.pop(f"quota:{int(user_id)}", None)

    async def issues(self, language: str | None = None) -> list[dict[str, Any]]:
        data = await self._call(
            "GET", "/issue", params={"take": REQUESTS_TAKE, "skip": 0, "filter": "all", "sort": "added"}
        )

        async def one(issue: dict[str, Any]) -> dict[str, Any]:
            media = issue.get("media") or {}
            info: dict[str, Any] = {}
            if media.get("tmdbId") and media.get("mediaType") in ("movie", "tv"):
                try:
                    info = await self.details(media["mediaType"], media["tmdbId"], language)
                except SeerrError:
                    info = {}
            return issue_of(issue, info)

        return list(await asyncio.gather(*(one(i) for i in (data or {}).get("results", []))))

    async def create_issue(self, body: dict[str, Any]) -> dict[str, Any]:
        result = await self._call("POST", "/issue", json=body)
        return {"id": (result or {}).get("id")}

    async def issue_status(self, issue_id: int, resolved: bool) -> None:
        await self._call("POST", f"/issue/{int(issue_id)}/{'resolved' if resolved else 'open'}")

    async def retry(self, request_id: int) -> None:
        await self._call("POST", f"/request/{int(request_id)}/retry")

    async def delete_request(self, request_id: int) -> None:
        await self._call("DELETE", f"/request/{int(request_id)}")

    async def update_request(self, request_id: int, body: dict[str, Any]) -> None:
        await self._call("PUT", f"/request/{int(request_id)}", json=body)
