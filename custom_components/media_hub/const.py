"""Constants of Media Hub."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "media_hub"
TITLE: Final = "Media Hub"
VERSION: Final = "1.15.1"

PANEL_URL: Final = "media-hub"
PANEL_ICON: Final = "mdi:movie-open-play"

# Config entry / options
CONF_SEERR_URL: Final = "seerr_url"
CONF_SEERR_KEY: Final = "seerr_api_key"
CONF_VERIFY_SSL: Final = "verify_ssl"
CONF_UPCOMING_DAYS: Final = "upcoming_days"
CONF_USERS: Final = "users"  # Home Assistant user id -> Seerr user id (who a request is made for)
CONF_REQUESTS: Final = "requests_for"  # who may request: "everyone" or "admins"
CONF_LIMITS: Final = "age_limits"  # Home Assistant user id -> the highest age rating shown to them (parental control)
CONF_NOTIFY: Final = "notify_requester"  # tell the person who asked when their request moves on
CONF_DISK_ALERT: Final = "disk_alert_gb"  # free space under which a folder is low (GB, 0: off)
CONF_WEBHOOK: Final = "webhook_id"  # Seerr's webhook into Home Assistant (in the entry's data)

DEFAULT_UPCOMING_DAYS: Final = 14
# The header on phones: "normal" (90 px) or "tall" (118 px, the scene under the title)
CONF_PHONE_HEADER: Final = "phone_header"
PHONE_HEADERS: Final = ("normal", "tall")
DEFAULT_NOTIFY: Final = True
DEFAULT_DISK_ALERT: Final = 0
AGE_LIMITS: Final = (0, 6, 10, 12, 14, 16, 18)
ISSUE_KINDS: Final = {"video": 1, "audio": 2, "subtitles": 3, "other": 4}
MIN_UPCOMING_DAYS: Final = 1
MAX_UPCOMING_DAYS: Final = 90
REQUESTS_EVERYONE: Final = "everyone"
REQUESTS_ADMINS: Final = "admins"
REQUESTS_FOR: Final = (REQUESTS_EVERYONE, REQUESTS_ADMINS)

# How often the server state (streams, queues, upcoming, requests) is read again.
REFRESH_SECONDS: Final = 60
# The discover lists (trending, popular…) change slowly: read again at most this often.
DISCOVER_TTL: Final = 30 * 60
# A filtered discover list, a title's recommendations: kept this long.
LISTS_TTL: Final = 30 * 60
# A user's request quota: kept a minute (it changes with each request, which forgets it).
QUOTA_TTL: Final = 60
# A title's details (from Seerr) kept this long.
DETAILS_TTL: Final = 12 * 60 * 60
DETAILS_CACHE_SIZE: Final = 500
# Items per carousel and per list.
CAROUSEL_SIZE: Final = 20
REQUESTS_TAKE: Final = 50
SEARCH_MAX: Final = 40
PEOPLE_MAX: Final = 6  # the people a search shows
CAST_MAX: Final = 40
MAKERS_MAX: Final = 4

# The integrations Media Hub reads, by role.
PLAYERS: Final = ("jellyfin", "plex", "emby", "embymedia", "music_assistant")
ARR_APPS: Final = ("sonarr", "radarr", "lidarr")
DOWNLOADERS: Final = ("qbittorrent", "transmission", "sabnzbd", "deluge", "nzbget")
STATS_APPS: Final = ("tautulli",)
SEERR_DOMAIN: Final = "overseerr"
WATCHED: Final = (*PLAYERS, *STATS_APPS, *ARR_APPS, *DOWNLOADERS, SEERR_DOMAIN)
NAMES: Final = {
    "jellyfin": "Jellyfin",
    "plex": "Plex",
    "emby": "Emby",
    "embymedia": "Emby",
    "music_assistant": "Music Assistant",
    "tautulli": "Tautulli",
    "sonarr": "Sonarr",
    "radarr": "Radarr",
    "lidarr": "Lidarr",
    "qbittorrent": "qBittorrent",
    "transmission": "Transmission",
    "sabnzbd": "SABnzbd",
    "deluge": "Deluge",
    "nzbget": "NZBGet",
    "overseerr": "Seerr",
    "seerr": "Seerr",
}

# Seerr request / media statuses.
REQUEST_STATUS: Final = {1: "pending", 2: "approved", 3: "declined", 4: "failed", 5: "completed"}
MEDIA_STATUS: Final = {
    1: "unknown",
    2: "pending",
    3: "processing",
    4: "partial",
    5: "available",
    6: "deleted",
    7: "deleted",
}
ISSUE_TYPES: Final = {1: "video", 2: "audio", 3: "subtitles", 4: "other"}
ISSUE_STATUS: Final = {1: "open", 2: "resolved"}

# Discover lists of the Home tab: key -> Seerr path.
# Browsing (Home): the rankings, the trends among them, Seerr's last page the panel asks for.
BROWSE_RANKINGS: Final = ("popular", "day", "week", "rated", "recent", "upcoming")
BROWSE_TRENDING: Final = ("day", "week")
BROWSE_MAX_PAGE: Final = 50
BROWSE_RATED_VOTES: Final = 100
BROWSE_RECENT_VOTES: Final = 10
BROWSE_WINDOW_DAYS: Final = 180
BROWSE_DECADES: Final = (2020, 2010, 2000, 1990, 1980, 1970)
BROWSE_RATINGS: Final = (6, 7, 8)
BROWSE_RATING_VOTES: Final = 20

DISCOVER: Final = {
    "trending": "/discover/trending",
    "movies": "/discover/movies",
    "tv": "/discover/tv",
    "upcoming": "/discover/movies/upcoming",
}

# Posters: TMDB images, through the integration (the browser never talks to TMDB).
IMAGE_URL: Final = f"/api/{DOMAIN}/image"
IMAGE_HOST: Final = "https://image.tmdb.org/t/p"
IMAGE_SIZES: Final = ("w185", "w342", "w780", "original")

# Services
SERVICE_REQUEST: Final = "request"
SERVICE_APPROVE: Final = "approve_request"
SERVICE_DECLINE: Final = "decline_request"
SERVICE_SEARCH: Final = "search"
ATTR_QUERY: Final = "query"
ATTR_LANGUAGE: Final = "language"
ATTR_MEDIA_TYPE: Final = "media_type"
ATTR_TMDB_ID: Final = "tmdb_id"
ATTR_SEASONS: Final = "seasons"
ATTR_IS_4K: Final = "is_4k"
ATTR_SERVER_ID: Final = "server_id"
ATTR_PROFILE_ID: Final = "profile_id"
ATTR_ROOT_FOLDER: Final = "root_folder"
ATTR_REQUEST_ID: Final = "request_id"
MEDIA_TYPES: Final = ("movie", "tv")

REPAIR_SEERR_AUTH: Final = "seerr_invalid_auth"
SIGNAL_UPDATED: Final = f"{DOMAIN}_updated"
