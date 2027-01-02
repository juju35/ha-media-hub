# ha-media-hub

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-media-hub/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-media-hub/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-media-hub/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-media-hub/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-media-hub/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-media-hub/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-media-hub)](https://github.com/juju35/ha-media-hub/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-media-hub/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center">
  <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/custom_components/media_hub/brand/icon.png" alt="Media Hub" width="120">
</p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-media-hub">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

<p align="center">
  <a href="https://jellyfin.org"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/jellyfin.png" alt="Jellyfin" height="24"></a>&nbsp;&nbsp;
  <a href="https://www.plex.tv"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/plex.png" alt="Plex" height="24"></a>&nbsp;&nbsp;
  <a href="https://emby.media"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/emby.png" alt="Emby" height="24"></a>&nbsp;&nbsp;
  <a href="https://www.music-assistant.io"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/music_assistant.png" alt="Music Assistant" height="24"></a>&nbsp;&nbsp;
  <a href="https://tautulli.com"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/tautulli.png" alt="Tautulli" height="24"></a>&nbsp;&nbsp;
  <a href="https://sonarr.tv"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/sonarr.png" alt="Sonarr" height="24"></a>&nbsp;&nbsp;
  <a href="https://radarr.video"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/radarr.png" alt="Radarr" height="24"></a>&nbsp;&nbsp;
  <a href="https://lidarr.audio"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/lidarr.png" alt="Lidarr" height="24"></a>&nbsp;&nbsp;
  <a href="https://github.com/seerr-team/seerr"><img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/overseerr.png" alt="Seerr" height="24"></a>
</p>

<p align="center"><a href="https://juju35.github.io/homeassistant-projects/projects/ha-media-hub/manual/"><img src="https://img.shields.io/badge/%F0%9F%93%96%20User%20manual-start%20here-2E7D32?style=for-the-badge" alt="User manual — start here" height="36"></a></p>

<p align="center"><b>New to Media Hub?</b> The <a href="https://juju35.github.io/homeassistant-projects/projects/ha-media-hub/manual/">user manual</a> walks you through it: <a href="https://juju35.github.io/homeassistant-projects/projects/ha-media-hub/manual/getting-started/">getting started</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-media-hub/manual/browsing/">browsing</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-media-hub/manual/requesting/">requesting</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-media-hub/manual/administrators/">for administrators</a> · <a href="https://juju35.github.io/homeassistant-projects/projects/ha-media-hub/manual/troubleshooting/">troubleshooting</a></p>

Home Assistant integration with a **sidebar panel for your whole media server**: browse what is new and trending, search, open a title's page and **request** it from Seerr in one click; see what is playing (and pause it), what is coming up, what is downloading, and the server's health — without leaving Home Assistant, for the whole household.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-media-hub&category=integration)

<img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-home.png" alt="Media Hub panel, Home" width="800">

## Features

- **Home** — a search bar, the **activities** of a Logitech Harmony Hub (tap one to start it, **Turn off** to end it), what is **playing now** (artwork, time left, play / pause, stop and next, plus artist and album for music), then the carousels: **Recently added**, **Trending**, **Popular films**, **Popular series** and **Coming to cinemas**, each poster with its availability (*Available*, *Pending*, *Downloading*…)
- **Browse** — **All**, **Films** or **Series** at once, ranked (**Popular**, **Trending today / this week**, **Top rated**, **Recently released**, **Coming soon**), narrowed by **genre**, **streaming platform** (the platforms of Home Assistant's country), **decade**, **minimum rating** and **Available only** under **Filters** (or straight in the bar for trends); **More** stays available to load the next pages; each poster shows its TMDB rating; **Surprise me** opens a title already on the server, at random
- **A title's page** — in a drawer: backdrop and poster, year, runtime, age rating, rating, director or creators, genres (tap one to browse it), synopsis, cast with portraits (eight, then **Show more**), trailer link, and the **Request** button; for a series, the seasons to request (the ones already there are ticked and locked); the film's **saga** in release order and **You may also like** under it
- **Open and play** — on an available title's page, open it directly in Emby, Jellyfin or Plex (when Seerr supplies a standard or 4K web link), or pick a compatible online Emby, Jellyfin or Plex player under **Play on…** and press **Play** (requires a matching Seerr item ID, playback support, and control permission on the player)
- **A person's page** — tap an actor in the cast, a director or a creator, or find them with the search bar: their photo, biography and the titles they are **known for**, each opening its page
- **Links** — a title's or a person's page has its own address, for a notification, a card or a message: `/media-hub?title=movie-603`, `/media-hub?title=tv-1399` or `/media-hub?person=287` (TMDB ids); the browser's or the phone's Back closes it
- **Report a problem** — from a title in the library: video, audio, subtitles or other, the season and episode for a series, and a few words; it becomes a Seerr issue signed with the reporter's name
- **Advanced request** (administrators) — the Radarr / Sonarr server, the quality profile, the root folder and 4K, as Seerr offers them
- **Requests** — every request with who asked and when, filtered by status or **Mine**, with the user's **quota** left; administrators **approve** or **decline** (asked first), **edit** a pending request (seasons, server, quality profile, root folder), **retry** a failed one or **delete** one right in the list
- **Issues** — the problems reported, open or resolved; administrators **resolve** or **reopen** them
- **Calendar** — browse up to 90 days (14 by default) by month, week or poster agenda. Filter films, series and music. Artwork comes from matching requests, Home and Seerr search; a film or a series found there opens its page.
- **Downloads** — the Sonarr / Radarr / Lidarr queues and the active transfers of qBittorrent and Transmission, with their progress and time left, and the clients' download speeds; administrators **pause** and **resume** Transmission transfers and SABnzbd, and switch the **speed limit** of qBittorrent and Transmission
- **Recent history** (administrators) — under the queue, the last 50 jobs SABnzbd and NZBGet finished (their history and SABnzbd's archive merged), by day: name, time, size, **Completed** or **Failed** with the reason, a **N failed** count that filters them, the first 10 then **Show more**
- **Server** — four counters (streams, pending requests, downloads, free space), the streams with Tautulli's direct play / direct stream / transcode and bandwidth, the storage of each folder, the libraries' counts and whether each integration is connected; a folder under the **low disk space** threshold is shown in red
- **Modular** — each section only shows what Home Assistant has: no Seerr, no carousels (the rest still works); no Tautulli, no transcode figures
- **For the household** — the panel is open to every user: they browse and request (or only the administrators, an option); approving, declining and the settings stay the administrators'
- **Each user requests as themselves** — link each Home Assistant user to their Seerr account (Settings tab): their requests follow that account's permissions (auto-approval, limits). A user who is not an administrator never requests as the API key's account (Seerr's administrator, auto-approved)
- **Parental control** — an **age limit** per user (0+ to 18+): titles rated above it (and adult titles) are hidden from their carousels, search, browsing and people's pages, and can't be requested; the rating of Home Assistant's country first, then the United States'. The Calendar and Downloads tabs and what is playing, whose titles can't be rated, are hidden from them. Home Assistant's own entities are not filtered: `calendar.media_hub_upcoming` shows every title coming up in the Calendar dashboard
- **Tell the person who asked** — when their request is approved, declined or available, through [Notify Hub](https://github.com/juju35/ha-notify-hub) when it is installed, else straight to their Companion apps
- **Events for automations** — `media_hub_request_created`, `media_hub_request_approved`, `media_hub_request_declined` and `media_hub_available`
- **Seerr's webhook** — paste the URL shown in Settings into Seerr: the panel follows each change at once instead of every minute
- **Real posters, privately** — the posters and backdrops come through Home Assistant (`/api/media_hub/image/…`): the browsers never talk to TMDB. The artwork of **Now playing** is the media player's own: a few players give an outside address, which the browser then loads
- **Actions** — `media_hub.request`, `media_hub.approve_request`, `media_hub.decline_request` and `media_hub.search` for automations, scripts and cards (such as the approve / decline buttons of [ha-media-server-card](https://github.com/juju35/ha-media-server-card))
- **Entities** — pending requests, streams, downloads and open issues sensors, a calendar of what is coming up, and low disk space and service problem binary sensors, for automations and cards; a badge on the sidebar item counts the requests waiting for an administrator
- **An illustrated header per tab** — each tab has its title, its line of news and a scene drawn from your data: the living room's big screen (Home), the box office with the last requests' states (Requests), the repair bench (Issues), the cinema and the next four weeks' releases (Calendar), the conveyor with each download's progress (Downloads), the rack, the storage used and the screens served (Server), the projection booth (Settings). It calms down when nothing goes on, and the dark theme dims it
- Light and dark themes, 22 languages

## Supported integrations

Media Hub talks to Seerr itself (search, details, requests); everything else is read from the integrations already in Home Assistant:

| | Integration | What the panel shows |
|:---:|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/overseerr.png" alt="Seerr" height="16"> | [Seerr](https://github.com/seerr-team/seerr) (Overseerr, Jellyseerr), through its own connection | Search, carousels, titles' pages, requests, approve and decline |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/jellyfin.png" alt="Jellyfin" height="16"> | [Jellyfin](https://www.home-assistant.io/integrations/jellyfin/) (built in) | Sessions: what is playing, on which device, how far; play / pause; direct playback |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/plex.png" alt="Plex" height="16"> | [Plex](https://www.home-assistant.io/integrations/plex/) (built in) | Sessions; direct playback; the libraries' counts |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/emby.png" alt="Emby" height="16"> | [Emby](https://www.home-assistant.io/integrations/emby/) (built in) / `embymedia` | Sessions; direct playback |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/music_assistant.png" alt="Music Assistant" height="16"> | [Music Assistant](https://www.home-assistant.io/integrations/music_assistant/) (built in) | Sessions: what is playing, artist and album, on which speaker, how far; play / pause |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/tautulli.png" alt="Tautulli" height="16"> | [Tautulli](https://www.home-assistant.io/integrations/tautulli/) (built in) | Streams per user, direct play / direct stream / transcode, bandwidth |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/sonarr.png" alt="Sonarr" height="16"> | [Sonarr](https://www.home-assistant.io/integrations/sonarr/) (built in) | Upcoming episodes, queue, disk space, series count |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/radarr.png" alt="Radarr" height="16"> | [Radarr](https://www.home-assistant.io/integrations/radarr/) (built in) | Upcoming films (calendar), queue, disk space, films count |
| <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/images/lidarr.png" alt="Lidarr" height="16"> | [Lidarr](https://www.home-assistant.io/integrations/lidarr/) (built in) | Upcoming albums, queue, disk space, albums count |
| | [qBittorrent](https://www.home-assistant.io/integrations/qbittorrent/), [Transmission](https://www.home-assistant.io/integrations/transmission/), [SABnzbd](https://www.home-assistant.io/integrations/sabnzbd/), [Deluge](https://www.home-assistant.io/integrations/deluge/), [NZBGet](https://www.home-assistant.io/integrations/nzbget/) (built in) | Active transfers (qBittorrent, Transmission), download speeds, connection; the recent history of SABnzbd and NZBGet |
| | [Logitech Harmony Hub](https://www.home-assistant.io/integrations/harmony/) (built in) | Its activities on Home: the current one, start another, turn off. A hub's `remote` entity hidden in Home Assistant stays out of the panel |

The recent history is the one place Media Hub talks to a download client itself: Home Assistant's SABnzbd and NZBGet integrations have no history action, so it reads each client's API (`mode=history`, NZBGet's `history`) with the address and key of that integration's entry. The key never leaves Home Assistant, and the history is shown to the administrators only. qBittorrent, Transmission and Deluge tell no finished date or failure, so they have no history.

Where an app has a list action in Home Assistant (`sonarr.get_upcoming`, `radarr.get_queue`…), Media Hub uses it; otherwise it reads what the app's sensors list.

## Prerequisites

- Home Assistant 2024.12 or later
- For the browsing and the requests: [Seerr](https://github.com/seerr-team/seerr) (or Overseerr, Jellyseerr) and its API key (Seerr → Settings → General → API Key)

<!-- ha-marketplace:exclude-start -->
## Installation

### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-media-hub&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-media-hub` — Type: **Integration**
3. Open **Media Hub** and click **Install**
4. Restart Home Assistant

The panel is **part of the integration** (served at `/media_hub_static/media-hub-panel.js`): nothing to add to the dashboard resources. After an update, refresh the browser (clear the companion app cache if needed).

### Manual

Download `media_hub.zip` from the latest GitHub release and extract `custom_components/media_hub/` to `/config/custom_components/media_hub/`, then restart Home Assistant. If installing from a source checkout, build the panel bundle first with `npm ci && npm run build`.
<!-- ha-marketplace:exclude-end -->

## Configuration

### Integration

**Settings → Devices and services → Add integration → Media Hub**. Enter Seerr's address (`http://192.168.1.10:5055`) and API key — or leave both empty to set Seerr up later: the panel then shows what is playing, coming up and downloading.

**Configure** (options): Seerr's address, API key (never shown again: leave it empty to keep the current one) and certificate check, who may request (**Everyone** or **Administrators only**) and the days ahead in the Calendar tab (1 to 90, default 14). Beyond 30 days, Sonarr needs its Home Assistant calendar enabled. Availability depends on each source.

### The Settings tab (administrators)

| Setting | Default | Description |
|---|---|---|
| Who may request | Everyone | Everyone, or the administrators only. Approving and declining are always the administrators' |
| Days ahead in Calendar | `14` | 1 to 90 |
| Seerr accounts | none | Each Home Assistant user's Seerr account: their requests are made for it, with its own permissions (auto-approval, limits). **Everyone else** is the account of the users left unlinked; with no one there, they can't request (the panel tells them to ask an administrator). Administrators can always request — as the API key's account when unlinked |
| Age limit | No limit | Per user who is not an administrator: 0+, 6+, 10+, 12+, 14+, 16+ or 18+. Titles with no known rating stay visible |
| Tell the person who asked | On | Notifies the user linked to the request's Seerr account when it is approved, declined or available |
| Low disk space alert | `0` (off) | Free space in GB under which a folder is shown in red and `binary_sensor.media_hub_low_disk_space` turns on |
| Header on phones | Normal | Tall: a 118 px header on phones, with each tab's scene under its title and the buttons |
| Seerr webhook | — | The URL to paste in **Seerr → Settings → Notifications → Webhook** (tick the notification types you want); Seerr's payload is not read, the hub only reads Seerr again at once |

### Actions

| Action | Fields | Description |
|---|---|---|
| `media_hub.request` | `media_type` (`movie` / `tv`), `tmdb_id`, optional `seasons`, `is_4k`, `server_id`, `profile_id`, `root_folder` | Requests a title (administrators and automations). Returns the request's `id` and `status` |
| `media_hub.approve_request` | `request_id` | Approves a pending request (administrators and automations) |
| `media_hub.decline_request` | `request_id` | Declines a pending request (administrators and automations) |
| `media_hub.search` | `query`, optional `language` | Searches Seerr and returns `{"results": [...]}` (respects the caller's age limit) |

With [ha-media-server-card](https://github.com/juju35/ha-media-server-card), its approve / decline buttons can call them directly:

```yaml
type: custom:media-server-card
requests_actions: true
approve_action:
  action: perform-action
  perform_action: media_hub.approve_request
decline_action:
  action: perform-action
  perform_action: media_hub.decline_request
```

### Entities

| Entity | Description |
|---|---|
| `sensor.media_hub_pending_requests` | Seerr requests waiting for an administrator |
| `sensor.media_hub_streams` | Streams playing now (sessions, or Tautulli's count) |
| `sensor.media_hub_downloads` | Items downloading (queues and active transfers) |
| `sensor.media_hub_open_issues` | Open Seerr issues |
| `calendar.media_hub_upcoming` | What is coming up (the Calendar tab): episodes and albums at their time, films all day |
| `binary_sensor.media_hub_low_disk_space` | On when a folder is under the low disk space threshold (attributes: `threshold_gb`, `folders`) |
| `binary_sensor.media_hub_service_problem` | On when a watched integration is in error or can't be reached, or Seerr doesn't answer (attribute: `services`) |

### Events

Fired when a refresh finds a change (not at start-up), with `request_id`, `title`, `media_type`, `tmdb_id`, `requested_by` and `status`:

| Event | When |
|---|---|
| `media_hub_request_created` | A new request |
| `media_hub_request_approved` | A request approved (by hand or automatically) |
| `media_hub_request_declined` | A request declined |
| `media_hub_available` | A requested title is available |

```yaml
triggers:
  - trigger: event
    event_type: media_hub_available
actions:
  - action: notify.living_room_tv
    data:
      message: "{{ trigger.event.data.title }} is ready to watch"
```

## Screenshots

### Panel

| Tab | Light | Dark |
|---|---|---|
| Home | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-home.png" alt="Home" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-home-dark.png" alt="Home, dark" width="400"> |
| A title's page | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-details.png" alt="A title's page" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-details-dark.png" alt="A title's page, dark" width="400"> |
| Search | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-search.png" alt="Search" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-search-dark.png" alt="Search, dark" width="400"> |
| Browse | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-browse.png" alt="Browse" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-browse-dark.png" alt="Browse, dark" width="400"> |
| Requests | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-requests.png" alt="Requests" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-requests-dark.png" alt="Requests, dark" width="400"> |
| Issues | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-issues.png" alt="Issues" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-issues-dark.png" alt="Issues, dark" width="400"> |
| A person's page | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-person.png" alt="A person's page" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-person-dark.png" alt="A person's page, dark" width="400"> |
| Calendar | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-calendar.png" alt="Calendar" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-calendar-dark.png" alt="Calendar, dark" width="400"> |
| Downloads | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-downloads.png" alt="Downloads" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-downloads-dark.png" alt="Downloads, dark" width="400"> |
| Server | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-server.png" alt="Server" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-server-dark.png" alt="Server, dark" width="400"> |
| Settings | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-settings.png" alt="Settings" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-settings-dark.png" alt="Settings, dark" width="400"> |
| On a phone | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/phone.png" alt="On a phone" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/phone-dark.png" alt="On a phone, dark" width="260"> |
| On a phone, tall header | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/phone-tall.png" alt="On a phone, tall header" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/phone-tall-dark.png" alt="On a phone, tall header, dark" width="260"> |

### Animation

Each tab's header, moving with what goes on:

| Tab | Header |
|---|---|
| **Home**<br>The big screen lights up with its posters while something plays; idle, it is off | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-header-playing.gif" alt="Home header, something playing" width="640"> |
| **Requests**<br>The last four requests with their state; the stamp moves while one waits | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-header-requests.gif" alt="Requests header, two requests waiting" width="640"> |
| **Issues**<br>The picture is broken while a problem is open, its kind in red; all green once solved | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-header-issues.gif" alt="Issues header, two problems open" width="640"> |
| **Calendar**<br>Four weeks from this Monday, a mark per day with a release, today outlined | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-header-calendar.gif" alt="Calendar header, releases coming up" width="640"> |
| **Downloads**<br>Up to three downloads with their progress, and the storage used | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-header-downloads.gif" alt="Downloads header, three downloads" width="640"> |
| **Server**<br>The storage used (red when a disk is low) and a screen lit per stream | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-header-server.gif" alt="Server header, two streams" width="640"> |
| **Settings**<br>The projector, the mixing desk and the remote | <img src="https://raw.githubusercontent.com/juju35/ha-media-hub/main/screenshots/panel-header-settings.gif" alt="Settings header, the projection booth" width="640"> |

The posters and logos in the screenshots are drawn placeholders; the panel shows the real posters.

## How it works

1. Every minute (and after each request, approval or decline), the hub reads the sessions, queues, calendars, disks and libraries from the integrations in Home Assistant, and the requests from Seerr. When something changed, the sensors and the open panels follow.
2. The carousels, the search and the titles' pages are asked of Seerr when the panel shows them, in the user's language; the discover lists are kept 30 minutes, the titles' details 12 hours.
3. A request goes to Seerr with the user's linked Seerr account, so Seerr applies that account's permissions.
4. Between two reads, the hub compares the requests: what changed fires the events and the notifications. With Seerr's webhook, the read happens at once.

## Development

The panel's source is split into ES modules under `src/media-hub-panel/` (entry `src/media-hub-panel/index.js`). `node scripts/build-frontend.mjs` (or `npm run build`) assembles them into `custom_components/media_hub/frontend/media-hub-panel.js`, not committed: build before the tests, the screenshots and the release. Modules share one scope once assembled, so top-level names stay unique; a new module must be listed in `index.js`.

```bash
npm ci && npm run build          # assembles the panel from src/ (not committed)
pip install -r requirements_test.txt && pytest
pip install playwright pillow && playwright install chromium
python scripts/screenshots.py    # renders the stills and the GIF (needs ffmpeg) into screenshots/
python scripts/layout_check.py   # the panel patches its DOM in place on state updates
```

### Releasing

1. Bump the version in `custom_components/media_hub/manifest.json`, `const.py` (`VERSION`) and `MEDIA_HUB_PANEL_VERSION` in `src/media-hub-panel/base.js` (the **Version consistency** check compares them)
2. Add a `## <version>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-media-hub/blob/main/CHANGELOG.md)
3. Merge to `main`, then run the **Release** workflow by hand (`gh workflow run release.yml`): it creates the tag and the GitHub release with the changelog sections as notes

## Translations

The integration and the panel follow the language of Home Assistant; the titles' metadata (synopsis, genres) comes from Seerr in that language. Currently supported:

| Language | Code |
|---|---|
| English | `en` |
| Français | `fr` |
| Deutsch | `de` |
| Español | `es` |
| Српски | `sr` |
| Srpski (latinica) | `sr-Latn` |
| Italiano | `it` |
| Nederlands | `nl` |
| Português (Portugal) | `pt` |
| Polski | `pl` |
| Română | `ro` |
| Dansk | `da` |
| Svenska | `sv` |
| Български | `bg` |
| Русский | `ru` |
| Українська | `uk` |
| Magyar | `hu` |
| Slovenčina | `sk` |
| Čeština | `cs` |
| Slovenščina | `sl` |
| Latviešu | `lv` |
| Ελληνικά | `el` |

Brazilian Portuguese (`pt-BR`): pt-BR uses the European Portuguese texts.

Contributions for additional languages are welcome!

## License

[MIT](https://github.com/juju35/ha-media-hub/blob/main/LICENSE)

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
