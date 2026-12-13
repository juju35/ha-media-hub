"""Constants of Media Hub."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "media_hub"
TITLE: Final = "Media Hub"
VERSION: Final = "1.0.0"

PANEL_URL: Final = "media-hub"
PANEL_ICON: Final = "mdi:television-play"

# Config entry / options
CONF_SEERR_URL: Final = "seerr_url"
CONF_SEERR_KEY: Final = "seerr_api_key"
CONF_VERIFY_SSL: Final = "verify_ssl"
CONF_UPCOMING_DAYS: Final = "upcoming_days"
CONF_USERS: Final = "users"  # Home Assistant user id -> Seerr user id (who a request is made for)
CONF_REQUESTS: Final = "requests_for"  # who may request: "everyone" or "admins"

DEFAULT_UPCOMING_DAYS: Final = 14
MIN_UPCOMING_DAYS: Final = 1
MAX_UPCOMING_DAYS: Final = 30
REQUESTS_EVERYONE: Final = "everyone"
REQUESTS_ADMINS: Final = "admins"
REQUESTS_FOR: Final = (REQUESTS_EVERYONE, REQUESTS_ADMINS)

# How often the server state (streams, queues, upcoming, requests) is read again.
REFRESH_SECONDS: Final = 60
# The discover lists (trending, popular…) change slowly: read again at most this often.
DISCOVER_TTL: Final = 30 * 60
# A title's details (from Seerr) kept this long.
DETAILS_TTL: Final = 12 * 60 * 60
DETAILS_CACHE_SIZE: Final = 500
# Items per carousel and per list.
CAROUSEL_SIZE: Final = 20
REQUESTS_TAKE: Final = 50
SEARCH_MAX: Final = 40

# The integrations Media Hub reads, by role.
PLAYERS: Final = ("jellyfin", "plex", "emby")
ARR_APPS: Final = ("sonarr", "radarr", "lidarr")
DOWNLOADERS: Final = ("qbittorrent", "transmission", "sabnzbd", "deluge", "nzbget")
STATS_APPS: Final = ("tautulli",)
SEERR_DOMAIN: Final = "overseerr"
WATCHED: Final = (*PLAYERS, *STATS_APPS, *ARR_APPS, *DOWNLOADERS, SEERR_DOMAIN)
NAMES: Final = {
    "jellyfin": "Jellyfin",
    "plex": "Plex",
    "emby": "Emby",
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
MEDIA_STATUS: Final = {1: "unknown", 2: "pending", 3: "processing", 4: "partial", 5: "available", 6: "deleted"}

# Discover lists of the Home tab: key -> Seerr path.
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
ATTR_MEDIA_TYPE: Final = "media_type"
ATTR_TMDB_ID: Final = "tmdb_id"
ATTR_SEASONS: Final = "seasons"
ATTR_IS_4K: Final = "is_4k"
ATTR_SERVER_ID: Final = "server_id"
ATTR_PROFILE_ID: Final = "profile_id"
ATTR_ROOT_FOLDER: Final = "root_folder"
ATTR_REQUEST_ID: Final = "request_id"
MEDIA_TYPES: Final = ("movie", "tv")

SIGNAL_UPDATED: Final = f"{DOMAIN}_updated"
