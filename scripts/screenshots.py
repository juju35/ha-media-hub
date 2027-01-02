"""Render the Media Hub panel with mock data and save the README screenshots.

Usage: python scripts/screenshots.py  (needs `pip install playwright pillow`, `playwright install chromium`, and ffmpeg
for the GIF). CHROMIUM_PATH=/path/to/chrome to use another browser. The clock is frozen so the dates stay the same.
The posters and the apps' logos are drawn here (no real artwork in the screenshots). A file is only rewritten when its
decoded pixels change: an unchanged render leaves no diff to commit.
"""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "custom_components/media_hub/frontend"
OUT = ROOT / "screenshots"
NOW = "2026-12-12T20:30:00+01:00"
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")

THEMES = {
    "light": {
        "--primary-background-color": "#e8eaed",
        "--secondary-background-color": "#f1f2f4",
        "--card-background-color": "#ffffff",
        "--primary-text-color": "#212121",
        "--secondary-text-color": "#727272",
        "--divider-color": "rgba(0,0,0,.12)",
    },
    "dark": {
        "--primary-background-color": "#111111",
        "--secondary-background-color": "#262626",
        "--card-background-color": "#1c1c1c",
        "--primary-text-color": "#e1e1e1",
        "--secondary-text-color": "#9b9b9b",
        "--divider-color": "rgba(225,225,225,.12)",
    },
}
COMMON = {"--success-color": "#43a047", "--warning-color": "#ffa600", "--error-color": "#db4437"}

PALETTE = [
    ("#1e3a5f", "#4dabf7"),
    ("#5f1e3a", "#f783ac"),
    ("#2b5f1e", "#a9e34b"),
    ("#5f4b1e", "#ffd43b"),
    ("#3b1e5f", "#b197fc"),
    ("#1e5f58", "#63e6be"),
    ("#5f2b1e", "#ff8787"),
]


def poster_svg(name: str) -> str:
    """An invented poster: a sky, a horizon and a shape, coloured from the file name."""
    h = int(hashlib.sha1(name.encode()).hexdigest(), 16)
    a, b = PALETTE[h % len(PALETTE)]
    shape = h % 3
    x = 30 + (h >> 4) % 140
    sun = f"<circle cx='{x}' cy='110' r='34' fill='{b}' opacity='.85'/>"
    hills = (
        f"<path d='M0 230 Q60 180 120 220 T200 200 V300 H0Z' fill='{b}' opacity='.35'/>"
        if shape == 0
        else f"<rect x='{x - 20}' y='150' width='40' height='110' fill='{b}' opacity='.4'/>"
        if shape == 1
        else f"<path d='M0 260 L70 170 L120 230 L160 190 L200 240 V300 H0Z' fill='{b}' opacity='.35'/>"
    )
    return (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 300'>"
        f"<defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{a}'/>"
        f"<stop offset='1' stop-color='#0b0b14'/></linearGradient></defs><rect width='200' height='300' fill='url(#g)'/>"
        f"{sun}{hills}<rect x='20' y='262' width='120' height='8' rx='4' fill='#fff' opacity='.55'/>"
        "<rect x='20' y='276' width='80' height='6' rx='3' fill='#fff' opacity='.3'/></svg>"
    )


APP_COLORS = {
    "jellyfin": "#aa5cc3",
    "plex": "#e5a00d",
    "sonarr": "#35c5f4",
    "radarr": "#ffc230",
    "lidarr": "#00a65b",
    "qbittorrent": "#2f67ba",
    "sabnzbd": "#f5c518",
    "tautulli": "#e5a00d",
    "overseerr": "#7b5cff",
    "transmission": "#d22c2c",
}


def app_svg(domain: str) -> str:
    color = APP_COLORS.get(domain, "#888")
    letter = domain[:1].upper()
    return (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
        f"<circle cx='32' cy='32' r='30' fill='{color}'/>"
        f"<text x='32' y='43' font-family='Roboto, sans-serif' font-size='30' font-weight='700' fill='#fff' "
        f"text-anchor='middle'>{letter}</text></svg>"
    )


def title(i, t, kind="movie", year=2025, status="unknown", rating=7.1):
    return {
        "id": 1000 + i,
        "type": kind,
        "title": t,
        "year": year,
        "poster": f"/poster{i:03d}.jpg",
        "backdrop": f"/backdrop{i:03d}.jpg",
        "overview": "",
        "rating": rating,
        "status": status,
    }


ROWS = {
    "recent": [
        title(1, "Glass Garden", status="available"),
        title(2, "North Line", "tv", 2024, "partial"),
        title(3, "The Long Harbour", status="available"),
        title(4, "Paper Kites", "tv", 2026, "available"),
        title(5, "Copper Valley", status="available"),
        title(6, "Night Ferry", status="available"),
        title(7, "Salt and Stone", "tv", 2023, "available"),
        title(8, "Blue Orchard", status="available"),
    ],
    "trending": [
        title(11, "Lanterns", year=2026),
        title(12, "The Quiet Signal", "tv", 2026, "pending"),
        title(13, "Iron Meadow", year=2026, status="processing"),
        title(14, "Second Spring", "tv", 2025),
        title(15, "Far Shore", year=2026, status="available"),
        title(16, "Small Hours", "tv", 2026),
        title(17, "Red Canyon", year=2025),
        title(18, "Echo Lake", year=2026),
    ],
    "movies": [title(20 + i, n, year=2025) for i, n in enumerate(("Weather Station", "Tide Clock", "Ash and Ember", "Hollow Pine", "Silver Gate", "Kite Season", "The Archivist", "Moth Light"))],
    "tv": [title(30 + i, n, "tv", 2025) for i, n in enumerate(("Harbour Watch", "The Lighthouse Keepers", "Ridge Road", "Open Water", "Mapmakers", "Bright Side", "Signal Hill", "Long Winter"))],
    "upcoming": [],
}  # fmt: skip

DETAIL = {
    **title(12, "The Quiet Signal", "tv", 2026, "partial", 8.2),
    "overview": "A radio operator on a remote island picks up a broadcast that should not exist, and the small town around "
    "her starts to listen.",
    "tagline": "Some signals are meant to be found.",
    "genres": [{"id": 18, "name": "Drama"}, {"id": 9648, "name": "Mystery"}, {"id": 10765, "name": "Sci-Fi"}],
    "makers": [{"id": 21, "name": "Ada Finch"}],
    "runtime": 48,
    "trailer": "https://example.com/trailer",
    "cast": [
        {"id": 7, "name": "Robin Vale", "character": "Ines", "photo": None},
        {"id": 8, "name": "Theo Marsh", "character": "Callum", "photo": None},
        {"id": 9, "name": "Nadia Brook", "character": "Wren", "photo": None},
        {"id": 10, "name": "Owen Hale", "character": "The Captain", "photo": None},
    ],
    "seasons": [
        {"number": 1, "name": "Season 1", "episodes": 8, "status": "available"},
        {"number": 2, "name": "Season 2", "episodes": 8, "status": "unknown"},
        {"number": 3, "name": "Season 3", "episodes": 6, "status": "unknown"},
    ],
    "requested": [],
    "media_id": 12,
    "age": 14,
    "blocked": False,
}


def _at(day, hour, minute=0):
    return f"2026-12-{day:02d}T{hour:02d}:{minute:02d}:00+01:00"


STATE = {
    "version": "1.0.0",
    "stamp": "abc",
    "now": NOW,
    "admin": True,
    "can_request": True,
    "days": 14,
    "seerr": {"configured": True, "ok": True, "version": "2.7.3"},
    "counts": {"streams": 2, "pending": 2, "downloads": 3},
    "streams": {
        "sessions": [
            {"player": "media_player.living_room_tv", "app": "jellyfin", "title": "North Line", "episode": "The Junction",
             "season": 1, "number": 6, "device": "Living room TV", "paused": False, "progress": 62, "controls": True,
             "can_stop": True, "can_next": True, "remaining": 18},
            {"player": "media_player.bedroom_tablet", "app": "plex", "title": "Glass Garden", "episode": "", "season": None,
             "number": None, "device": "Bedroom tablet", "paused": True, "progress": 24, "controls": True,
             "can_stop": True, "can_next": False, "remaining": 84},
        ],
        "tautulli": {"count": 2, "direct_play": 1, "direct_stream": 0, "transcode": 1, "bandwidth": 14.2, "bandwidth_unit": "Mbit/s"},
        "users": [
            {"user": "Sam", "title": "Glass Garden", "paused": True, "progress": 24, "decision": "transcode", "resolution": "1080p"},
            {"user": "Alex", "title": "North Line - S01E06", "paused": False, "progress": 62, "decision": "direct_play", "resolution": "4K"},
        ],
    },
    "upcoming": [
        {"app": "sonarr", "kind": "upcoming", "title": "Harbour Watch", "episode": "Low Tide", "season": 2, "number": 4,
         "date": _at(12, 21), "progress": None, "status": "", "eta": None},
        {"app": "sonarr", "kind": "upcoming", "title": "Paper Kites", "episode": "The Workshop", "season": 1, "number": 9,
         "date": _at(13, 3), "progress": None, "status": "", "eta": None},
        {"app": "radarr", "kind": "upcoming", "title": "Lanterns", "episode": "", "season": None, "number": None,
         "date": "2026-12-13T00:00:00+01:00", "progress": None, "status": "", "eta": None},
        {"app": "sonarr", "kind": "upcoming", "title": "Mapmakers", "episode": "North", "season": 3, "number": 1,
         "date": _at(15, 22), "progress": None, "status": "", "eta": None},
        {"app": "lidarr", "kind": "upcoming", "title": "Coastal Lines", "episode": "", "season": None, "number": None,
         "date": "2026-12-18T00:00:00+01:00", "progress": None, "status": "", "eta": None},
        {"app": "radarr", "kind": "upcoming", "title": "Iron Meadow", "episode": "", "season": None, "number": None,
         "date": "2026-12-19T00:00:00+01:00", "progress": None, "status": "", "eta": None},
    ],
    "downloads": {
        "items": [
            {"app": "radarr", "kind": "queue", "title": "Iron Meadow", "episode": "", "season": None, "number": None,
             "date": None, "progress": 86, "status": "downloading", "eta": "00:04:12"},
            {"app": "sonarr", "kind": "queue", "title": "Paper Kites", "episode": "", "season": 1, "number": 8,
             "date": None, "progress": 41, "status": "downloading", "eta": "00:18:40"},
            {"app": "qbittorrent", "kind": "torrent", "title": "Open Source Film Pack", "episode": "", "season": None,
             "number": None, "date": None, "progress": 12, "status": "downloading", "eta": "01:02:00"},
        ],
        "speeds": [{"app": "qbittorrent", "value": 24.6, "unit": "MB/s"}, {"app": "sabnzbd", "value": 0, "unit": "MB/s"}],
        "counts": [],
        "controls": [
            {"app": "sabnzbd", "kind": "pause", "entity_id": "button.sabnzbd_pause", "on": False},
            {"app": "qbittorrent", "kind": "speed_limit", "entity_id": "switch.qbittorrent_alternative_speed", "on": True},
        ],
    },
    # SABnzbd's and NZBGet's last finished jobs (administrators): 14, so the first 10 and "Show more (4)".
    "history": {
        "apps": ["sabnzbd", "nzbget"],
        "errors": [],
        "items": [
            {"app": app, "title": title, "date": date, "size": size, "status": status, "reason": reason}
            for app, title, date, size, status, reason in (
                ("sabnzbd", "Paper Kites S01E07", "2026-12-12T19:42:00+01:00", 1_610_612_736, "completed", ""),
                ("nzbget", "Coastal Lines", "2026-12-12T17:05:00+01:00", 734_003_200, "completed", ""),
                ("sabnzbd", "Mapmakers S02E10", "2026-12-12T14:20:00+01:00", 2_254_857_830, "failed",
                 "Unpacking failed, an expected file was not unpacked"),
                ("sabnzbd", "Far Shore", "2026-12-12T09:12:00+01:00", 8_589_934_592, "completed", ""),
                ("nzbget", "Small Hours S01E03", "2026-12-11T22:48:00+01:00", 1_073_741_824, "completed", ""),
                ("sabnzbd", "The Quiet Signal S02E01", "2026-12-11T21:30:00+01:00", 1_932_735_283, "completed", ""),
                ("nzbget", "Glass Garden", "2026-12-11T18:02:00+01:00", 6_442_450_944, "failed", "FAILURE/PAR"),
                ("sabnzbd", "North Line S01E06", "2026-12-11T11:15:00+01:00", 1_288_490_188, "completed", ""),
                ("sabnzbd", "Red Canyon", "2026-12-10T23:40:00+01:00", 12_884_901_888, "completed", ""),
                ("nzbget", "Harbour Lights", "2026-12-10T20:10:00+01:00", 524_288_000, "completed", ""),
                ("sabnzbd", "Paper Kites S01E06", "2026-12-10T19:00:00+01:00", 1_610_612_736, "completed", ""),
                ("sabnzbd", "Iron Meadow", "2026-12-09T22:05:00+01:00", 9_663_676_416, "completed", ""),
                ("nzbget", "Night Ferry", "2026-12-09T18:30:00+01:00", 3_221_225_472, "completed", ""),
                ("sabnzbd", "Mapmakers S02E09", "2026-12-09T15:00:00+01:00", 2_147_483_648, "completed", ""),
            )
        ],
    },
    "requests": [
        {"id": 42, "status": "pending", "type": "tv", "tmdb_id": 1012, "title": "The Quiet Signal", "year": 2026,
         "poster": "/poster012.jpg", "is4k": False, "seasons": [2, 3], "user": "Sam", "created": "2026-12-12T18:00:00Z"},
        {"id": 41, "status": "pending", "type": "movie", "tmdb_id": 1017, "title": "Red Canyon", "year": 2025,
         "poster": "/poster017.jpg", "is4k": True, "seasons": [], "user": "Alex", "user_id": 1, "created": "2026-12-11T09:30:00Z"},
        {"id": 39, "status": "processing", "type": "movie", "tmdb_id": 1013, "title": "Iron Meadow", "year": 2026,
         "poster": "/poster013.jpg", "is4k": False, "seasons": [], "user": "Sam", "created": "2026-12-09T20:10:00Z"},
        {"id": 35, "status": "available", "type": "movie", "tmdb_id": 1015, "title": "Far Shore", "year": 2026,
         "poster": "/poster015.jpg", "is4k": False, "seasons": [], "user": "Alex", "user_id": 1, "created": "2026-12-02T17:45:00Z"},
        {"id": 31, "status": "declined", "type": "tv", "tmdb_id": 1016, "title": "Small Hours", "year": 2026,
         "poster": "/poster016.jpg", "is4k": False, "seasons": [1], "user": "Sam", "created": "2026-11-28T12:00:00Z"},
    ],
    "request_counts": {"pending": 2},
    "issues": [
        {"id": 5, "type": "audio", "status": "open", "media_type": "tv", "tmdb_id": 1012, "title": "The Quiet Signal",
         "poster": "/poster012.jpg", "season": 1, "episode": 4, "message": "No sound after 10 minutes",
         "user": "Sam", "created": "2026-12-12T20:00:00Z"},
        {"id": 4, "type": "subtitles", "status": "open", "media_type": "movie", "tmdb_id": 1015, "title": "Far Shore",
         "poster": "/poster015.jpg", "season": None, "episode": None, "message": "The French subtitles are late",
         "user": "Alex", "created": "2026-12-10T19:15:00Z"},
        {"id": 2, "type": "video", "status": "resolved", "media_type": "movie", "tmdb_id": 1017, "title": "Red Canyon",
         "poster": "/poster017.jpg", "season": None, "episode": None, "message": "Freezes at the start",
         "user": "Sam", "created": "2026-12-01T21:40:00Z"},
    ],
    "disks": [
        {"path": "/data/media", "free": 1240.5, "total": 7451.9, "unit": "GB", "app": "radarr"},
        {"path": "/data/downloads", "free": 182.3, "total": 931.5, "unit": "GB", "app": "sonarr"},
    ],
    "libraries": [
        {"app": "radarr", "kind": "movies", "name": "", "count": 842},
        {"app": "sonarr", "kind": "series", "name": "", "count": 116},
        {"app": "lidarr", "kind": "albums", "name": "", "count": 431},
    ],
    "services": [
        {"domain": "jellyfin", "name": "Jellyfin", "title": "Home server", "state": "ok"},
        {"domain": "plex", "name": "Plex", "title": "Plex", "state": "ok"},
        {"domain": "tautulli", "name": "Tautulli", "title": "Tautulli", "state": "ok"},
        {"domain": "sonarr", "name": "Sonarr", "title": "Sonarr", "state": "ok"},
        {"domain": "radarr", "name": "Radarr", "title": "Radarr", "state": "ok"},
        {"domain": "lidarr", "name": "Lidarr", "title": "Lidarr", "state": "retry"},
        {"domain": "qbittorrent", "name": "qBittorrent", "title": "qBittorrent", "state": "ok"},
    ],
    "found": ["jellyfin", "plex", "tautulli", "sonarr", "radarr", "lidarr", "qbittorrent"],
    "options": {"requests_for": "everyone", "upcoming_days": 14, "users": {"u1": 3, "*": 4}, "age_limits": {"u2": 10},
                "notify_requester": True, "disk_alert_gb": 100},
    "webhook": "https://home.example.com/api/webhook/0123456789abcdef0123456789abcdef",
}  # fmt: skip

USERS = {
    "ha": [{"id": "u0", "name": "Alex", "admin": True}, {"id": "u1", "name": "Sam", "admin": False},
           {"id": "u2", "name": "Wall tablet", "admin": False}],
    "seerr": [{"id": 1, "name": "Admin"}, {"id": 3, "name": "Sam"}, {"id": 4, "name": "Family"}],
}  # fmt: skip

OPTIONS = {"servers": [{"id": 0, "name": "Sonarr", "is4k": False, "default": True, "profile": 4, "folder": "/data/tv",
           "profiles": [{"id": 4, "name": "HD-1080p"}, {"id": 6, "name": "Ultra-HD"}],
           "folders": [{"path": "/data/tv", "free": None}]}]}  # fmt: skip

# Panel shots: (file stem, tab, extra step)
PANEL_SHOTS = [
    ("home", "home", None),
    ("details", "home", "details"),
    ("search", "home", "search"),
    ("browse", "home", "browse"),
    ("requests", "requests", None),
    ("issues", "issues", None),
    ("person", "home", "person"),
    ("calendar", "calendar", None),
    ("downloads", "downloads", None),
    ("server", "server", None),
    ("settings", "settings", None),
]

# The headers' GIFs: (tab, file stem)
HEADER_GIFS = [
    ("home", "playing"),
    ("requests", "requests"),
    ("issues", "issues"),
    ("calendar", "calendar"),
    ("downloads", "downloads"),
    ("server", "server"),
    ("settings", "settings"),
]

SEARCH = [ROWS["trending"][1], ROWS["recent"][1], ROWS["tv"][0], ROWS["movies"][2]]


def page_html(theme, width):
    css = ";".join(f"{k}:{v}" for k, v in {**THEMES[theme], **COMMON}.items())
    return (
        f"<!doctype html><html><head><base href='http://ha.test/'><style>html,body{{margin:0;"
        f"background:var(--primary-background-color);font-family:Roboto,sans-serif;{css}}}"
        f"#root{{width:{width}px;box-sizing:content-box}}</style></head><body><div id='root'></div></body></html>"
    )


def hass(theme):
    return {
        "states": {
            "sensor.media_hub_pending_requests": {
                "state": "2",
                "attributes": {"media_hub": True, "stamp": "abc"},
                "last_updated": NOW,
            },
            # A Harmony Hub with an activity running: Home shows its activities and "Turn off".
            "remote.living_room": {
                "entity_id": "remote.living_room",
                "state": "on",
                "attributes": {
                    "friendly_name": "Living room",
                    "activity_list": ["Watch a film", "Watch TV", "Listen to music"],
                    "current_activity": "Watch a film",
                    "activity_starting": None,
                },
            },
        },
        "entities": {"remote.living_room": {"entity_id": "remote.living_room", "platform": "harmony"}},
        "user": {"is_admin": True, "name": "Alex"},
        "themes": {"darkMode": theme == "dark"},
        "locale": {"language": "en"},
        "language": "en",
    }


def save(src: Path, dest: Path):
    """Keep the old file when its pixels are the same."""
    if dest.exists() and dest.suffix == ".png":
        with Image.open(src) as a, Image.open(dest) as b:
            if a.size == b.size and not ImageChops.difference(a.convert("RGBA"), b.convert("RGBA")).getbbox(
                alpha_only=False
            ):
                return
    shutil.copyfile(src, dest)
    print("wrote", dest.relative_to(ROOT))


def routes(page):
    def image(route):
        name = urlparse(route.request.url).path.rsplit("/", 1)[-1]
        route.fulfill(status=200, content_type="image/svg+xml", body=poster_svg(name))

    def brand(route):
        domain = urlparse(route.request.url).path.split("/")[2]
        route.fulfill(status=200, content_type="image/svg+xml", body=app_svg(domain))

    page.route("**/api/media_hub/image/**", image)
    page.route("https://brands.home-assistant.io/**", brand)
    page.route("http://ha.test/", lambda r: r.fulfill(status=200, content_type="text/html", body="<html></html>"))


MOCK_WS = """
  window.mhMock = (state, rows, detail, users, options, search) => async (m) => {
    if (m.type === 'media_hub/state' || m.type === 'media_hub/refresh') return state;
    if (m.type === 'media_hub/home') return rows;
    if (m.type === 'media_hub/details') return detail;
    if (m.type === 'media_hub/users') return users;
    if (m.type === 'media_hub/request_options') return options;
    if (m.type === 'media_hub/search') return { results: search, people: [{ id: 7, name: 'Robin Vale', photo: null, known_for: ['The Quiet Signal', 'North Line'] }] };
    if (m.type === 'media_hub/related') return { results: search };
    if (m.type === 'media_hub/filters') return { genres: [{ id: 16, name: 'Animation' }, { id: 18, name: 'Drama' }],
      providers: [{ id: 8, name: 'Netflix' }, { id: 337, name: 'Disney+' }] };
    if (m.type === 'media_hub/browse') return { results: [...rows.movies, ...rows.trending].filter((t) => t.type === m.media_type), more: true };
    if (m.type === 'media_hub/me') return { seerr_id: 1, quota: { movie: { limit: 10, days: 7, used: 3, remaining: 7 }, tv: {} } };
    if (m.type === 'media_hub/person') return { id: 7, name: 'Robin Vale', photo: null, known_for: 'Acting',
      biography: 'Robin Vale is a stage and screen actor known for quiet, patient characters.',
      titles: search.map((t, i) => ({ ...t, role: ['Ines', 'Herself', 'Captain Shaw', 'Wren'][i] || '' })) };
    return {};
  };
  // Every animation stopped at its start: the CSS ones (in the shadow roots too) and the SVG ones (SMIL).
  window.mhFreeze = (t = 0) => {
    const all = (root) => [...root.getAnimations(), ...[...root.querySelectorAll('*')].filter((e) => e.shadowRoot).flatMap((e) => all(e.shadowRoot))];
    all(document).forEach((a) => { a.pause(); a.currentTime = t * 1000; });
    const p = document.querySelector('media-hub-panel');
    for (const svg of p?.shadowRoot?.querySelectorAll('svg.scene') || []) { svg.pauseAnimations(); svg.setCurrentTime(t); }
  };
"""


def mount(page, theme, tab, width=1100):
    # The address of the last shot (a title's page, a tab) must not open in this one.
    page.evaluate("history.replaceState(null, '', '/')")
    page.set_content(page_html(theme, width))
    page.add_script_tag(content=MOCK_WS)
    page.add_script_tag(content=(FRONTEND / "media-hub-panel.js").read_text(encoding="utf-8"))
    page.evaluate(
        """async ([h, state, rows, detail, users, options, search, tab]) => {
             h.callWS = mhMock(state, rows, detail, users, options, search); h.callService = async () => {};
             const p = document.createElement('media-hub-panel'); p._tab = tab;
             document.getElementById('root').append(p); p.hass = h;
             await new Promise((r) => setTimeout(r, 80)); }""",
        [hass(theme), STATE, ROWS, DETAIL, USERS, OPTIONS, SEARCH, tab],
    )
    page.add_style_tag(content="media-hub-panel{display:block}")
    page.evaluate("document.querySelector('media-hub-panel').shadowRoot.querySelector('.page').style.minHeight = '0'")


def settle(page):
    page.evaluate(
        "async () => { await new Promise((r) => setTimeout(r, 120)); await Promise.all([...document.querySelector('media-hub-panel').shadowRoot.querySelectorAll('img')].map((i) => { i.loading = 'eager'; return Promise.race([i.decode().catch(() => {}), new Promise((r) => setTimeout(r, 2000))]); })); mhFreeze(); }"
    )


def shoot_panel(page, tmp, stem, tab, step, theme):
    # The drawer is fixed to the viewport: tall enough for the whole title's page, its Request button included.
    page.set_viewport_size({"width": 1100, "height": 1240 if step in ("details", "person") else 900})
    mount(page, theme, tab)
    panel = "document.querySelector('media-hub-panel')"
    if step == "details":
        page.evaluate(
            f"async () => {{ await {panel}._open('tv', 1012); {panel}._detail.seasons = [2]; {panel}._render(); }}"
        )
        page.evaluate(f"async () => {{ await {panel}._requestOptions(); }}")
    elif step == "person":
        page.evaluate(f"async () => {{ await {panel}._open('tv', 1012); await {panel}._openPerson(7); }}")
    elif step == "browse":
        # Films, top rated, the filters open with a genre picked.
        page.evaluate(f"""async () => {{ const p = {panel}; Object.assign(p._browse, {{ ranking: 'rated', genre: '18', filtersOpen: true }});
            p.shadowRoot.querySelector('[data-act="browse-kind"][data-kind="movie"]').click();
            await new Promise((r) => setTimeout(r, 200)); }}""")
    elif step == "search":
        page.evaluate(f"""async () => {{ const q = {panel}.shadowRoot.querySelector('#q'); q.value = 'signal';
            q.dispatchEvent(new Event('input', {{ bubbles: true, composed: true }}));
            await new Promise((r) => setTimeout(r, 500)); }}""")
    settle(page)
    name = f"panel-{stem}{'-dark' if theme == 'dark' else ''}.png"
    if step in ("details", "person"):
        # The drawer is fixed to the viewport: the shot is the viewport, the page under it dimmed.
        page.screenshot(path=tmp / name, animations="disabled")
    else:
        page.locator("#root").screenshot(path=tmp / name, animations="disabled")
    save(tmp / name, OUT / name)


def shoot_phone(page, tmp, theme, choice):
    """On a phone, with the normal header and the tall one (Settings › Header on phones)."""
    page.set_viewport_size({"width": 390, "height": 520})
    STATE["phone_header"] = choice
    mount(page, theme, "home", 390)
    STATE.pop("phone_header")
    settle(page)
    name = f"phone{'-tall' if choice == 'tall' else ''}{'-dark' if theme == 'dark' else ''}.png"
    page.screenshot(path=tmp / name, animations="disabled")
    save(tmp / name, OUT / name)


def gif_header(page, tmp, tab, stem):
    """A tab's header, its scene moving: one loop (MHP_LOOP, 3 s)."""
    if not shutil.which(FFMPEG):
        print("ffmpeg missing: GIF skipped")
        return
    page.set_viewport_size({"width": 1100, "height": 900})
    mount(page, "light", tab)
    settle(page)
    frames = tmp / f"frames-{tab}"
    frames.mkdir(exist_ok=True)
    top = page.locator("media-hub-panel >> .top")
    for i in range(15):
        page.evaluate("(t) => mhFreeze(t)", i * 0.2)
        top.screenshot(path=frames / f"{i:03d}.png")
    gif = tmp / f"panel-header-{stem}.gif"
    subprocess.run(
        [FFMPEG, "-loglevel", "error", "-y", "-framerate", "5", "-i", str(frames / "%03d.png"),
         "-vf", "split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none", "-loop", "0", str(gif)],
        check=True,
    )  # fmt: skip
    dest = OUT / gif.name
    if not dest.exists() or _gif_frames(gif) != _gif_frames(dest):
        shutil.copyfile(gif, dest)
        print("wrote", dest.relative_to(ROOT))


def _gif_frames(path):
    with Image.open(path) as im:
        out = []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            out.append(im.convert("RGBA").tobytes())
        return out


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir, sync_playwright() as pw:
        tmp = Path(tmpdir)
        # --disable-partial-raster: a repaint redraws whole tiles, so the same capture comes out with the same pixels
        # from one run to the next.
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH") or None, args=["--disable-partial-raster"]
        )
        page = browser.new_page(viewport={"width": 1100, "height": 900}, device_scale_factor=2)
        page.clock.set_fixed_time(NOW)
        routes(page)
        page.goto("http://ha.test/")
        for theme in THEMES:
            for stem, tab, step in PANEL_SHOTS:
                shoot_panel(page, tmp, stem, tab, step, theme)
            for choice in ("normal", "tall"):
                shoot_phone(page, tmp, theme, choice)
        for tab, stem in HEADER_GIFS:
            gif_header(page, tmp, tab, stem)
        browser.close()
    print(json.dumps(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
