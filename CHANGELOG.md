# Changelog

## 1.16.0 - 2027-01-01

### Features
- **Harmony Hub activities**: Home shows the activities of a Logitech Harmony Hub set up in Home Assistant. Tap one (*Watch a film*…) to start it, **Turn off** to end it; the current one is outlined, and follows the remote control at once.

## 1.15.5 - 2026-12-30

### Performance
- The JavaScript files of the release are minified: they are about a quarter smaller, so dashboards download and read them faster.
- **Lighter panel**: it loads only the language shown, instead of carrying the 22 of them: about half less to download. On a slow connection, its first opening may show English for an instant.

## 1.15.4 - 2026-12-29

### Performance
- The panel opens faster the first time after an update, away from home above all: Home Assistant now sends the files of the integration compressed, 120 KB instead of 450 KB

## 1.15.3 - 2026-12-28

### Fixes

- Calendar: a release at midnight sharp keeps its time, and `calendar.media_hub_upcoming` turns on and off at the start and the end of each event.
- Playback: a title partly available can be played, an only player is picked at once, and a player that refuses says so.
- Storage: SABnzbd's free and total space make one line, and a disk seen through several folders counts once in the free space.
- Downloads: torrents that only seed are left out; NZBGet's speed and free space are read.
- Age limits: the strictest rating of a country is used, more countries' ratings are known (Canada, Australia, Hong Kong, Mexico), and a title hidden by a limit gives away nothing more.
- Now playing: a user only sees the players they may see in Home Assistant.
- The options no longer send Seerr's API key back to the browser: leave it empty to keep it.
- The diagnostics hide the users, the messages and the folders.
- Seerr's, SABnzbd's and NZBGet's answers are limited in size, and the posters no longer follow redirects.
- One notification, not two, when a request is approved and available at once.
- Panel: the rating stars stand out more, better use with a keyboard, a screen reader and reduced motion, and no more jump of the page when the header folds on a phone with a notch.
- Faster refresh: Seerr, the *arr apps and the download clients are read at the same time.

## 1.15.2 - 2026-12-25

### Fixes

- Search: titles with punctuation such as `:`, `'` or `!` (e.g. "Dexter: Resurrection") no longer fail with an HTTP 400 from Seerr, in the panel, the calendar and the `media_hub.search` action.
- A request made by a user who is not an administrator is now made as their Seerr account, so that Seerr applies its own approval rules: it was always approved at once.
- Users who are not administrators no longer receive the integrations' titles, nor a request's server, quality profile and folder.
- A title beyond a user's age limit no longer gives its name, genres and seasons.
- At most 5 problems reported in 10 minutes by a user who is not an administrator.
- Seerr's address may redirect to itself or to its https version only; the diagnostics hide the integrations' titles; posters use less memory.
- Restore calendar posters when Seerr omits an author's name from a series title. Continue with fallback searches after a refused lookup.

## 1.15.1 - 2026-12-22

### Fixes
- Going back then closing a title's page at once (**Escape** twice) no longer leaves the panel.
- A genre reached with the keyboard keeps its focus when the title's page updates.
- The titles a person found by the search is known for are no longer cut short when there is room for them.

## 1.15.0 - 2026-12-22

### Features
- Each tab has its own header: its title, its line of news and an illustrated scene, day and night. Home gets a living room, Requests a box office, Issues a repair bench, Calendar a cinema street, Downloads a conveyor, Server a server room, Settings a projection booth.
- The scenes follow your data: the last requests' states, the kinds of problem open, the releases of the next four weeks, each download's progress, the storage used, a screen per stream.
- The header's icon takes the colour of its tab's state.
- On phones, the **Tall** header shows the whole scene of each tab under its title.

## 1.14.0 - 2026-12-22

### Features
- The illustrated header is redrawn as a film evening seen from behind the sofa, day and night, with a big screen of posters.
- While something plays, two people watch it and the chosen poster breathes; idle, the screen is off and the sofa empty.

## 1.13.0 - 2026-12-22

### Features
- A title's page names who made it: a film's directors, a series' creators, each opening their page.
- The cast goes beyond the first eight: **Show more** lists up to 40 names.
- Tap a genre on a title's page to browse the films or series of that genre.
- The search finds people too: tap one to open their page.

## 1.12.0 - 2026-12-22

### Features
- A title's or a person's page has its own address (`/media-hub?title=movie-603`, `?title=tv-1399`, `?person=287`), to share it or open it from a notification or a card.
- The browser's or the phone's **Back** goes back one page in the drawer, then closes it.
- Tap a title in **Requests** or **Issues**, not only its poster, to open its page.

### Fixes
- Going back to a title's page returns to where it was, no longer to its top.
- A person's page is laid out from top to bottom: its text ran off the side of the screen and the close button sat at the bottom.
- A long status (such as French *En partie disponible*) no longer runs off a small poster.

## 1.11.0 - 2026-12-22

### Features
- Add **Header on phones** to Settings: Tall gives phones a 118 px header, with the scene under the title and the buttons.
- Draw the header, the tabs and the folded bar up to the edges of the screen on phones with a status bar, a camera or a status capsule, their content staying clear of it.

## 1.10.0 - 2026-12-22

### Features
- Add detail to the living room in the illustrated header.

## 1.9.0 - 2026-12-22

### Features
- **Now playing** shows the player's artwork and the time left, with **stop** and **next** next to play / pause.
- Downloads (administrators): pause and resume SABnzbd, and switch the speed limit of qBittorrent and Transmission.
- A film or a series of the Calendar opens its page.
- The pending pill, the **Pending requests** and **Downloading** counters and the **N failed** count can be tapped.
- Cast portraits, the free space of each root folder, the whole biography on tap, and the **/** key to search.
- A title's page slides in, keeps its buttons in view, and gives the focus back when it closes.

## 1.8.0 - 2026-12-22

### Features
- A film's page shows its saga, in release order, above **You may also like**.
- Browse by **decade** and **minimum rating**, and **Surprise me**: a title already on the server, at random.
- `media_hub.search`: search Seerr from an automation or a script.
- `sensor.media_hub_open_issues` and `binary_sensor.media_hub_service_problem` (an app that can't be reached, or Seerr that doesn't answer).
- Home Assistant's Repairs tell when Seerr refuses the API key.

### Fixes
- A request Seerr marks as completed shows as **Available**, fires `media_hub_available` and tells the person who asked.
- Deleting a request, or changing Seerr's address, no longer announces old requests as new.
- The service problem and low disk space sensors follow at once when Seerr stops answering or the threshold changes.
- Age limits: what is playing is no longer shown to a user with an age limit; India's "A" rating counts as 18+.
- An answer that isn't Seerr's (a proxy's sign-in page) is reported as unreachable; a refused request shows Seerr's reason, such as a quota used up.
- An update no longer moves the caret of a report being written nor closes an open list; a failed save keeps the changes in **Settings**.

## 1.7.3 - 2026-12-21

### Fixes
- 4K requests follow the 4K status of the title: no more early "available" when only the HD version is there.
- `media_hub_request_approved` also fires when a request goes straight from pending or failed to processing.
- A title's details are read again as soon as one of its requests changes.
- Age limits: a blocked title no longer sends its artwork, summary, cast or trailer to the panel, and can't be reported.
- Diagnostics hide the webhook id; the image view only serves images, with stricter security headers.
- Requests keep their actions after an edit or a retry; free space adds up disks in different units; Escape closes the drawer wherever the focus is; the sidebar badge is cleared for non-administrators.

### Performance
- Sources are read in parallel, and the same title is asked to Seerr only once at a time.
- Playback sessions update about a second after a player changes; the panel stops polling while its tab is hidden.

## 1.7.2 - 2026-12-18

### Fixes
- Fix broken screenshot links in the user guide and update the user guide and README (`0+` parental limit, **Available only**, **Open in…** / **Play on…**, Music Assistant, `embymedia`, Deluge and NZBGet).

## 1.7.1 - 2026-12-17

### Fixes
- Improve Greek (`el`) grammar, gender agreement and natural phrasing across the integration and sidebar panel.

## 1.7.0 - 2026-12-17

### Features
- Show Music Assistant (`music_assistant`) playback sessions (with artist and album metadata, play/pause) and service status in the panel.

## 1.6.0 - 2026-12-17

### Features
- Play available Seerr titles on compatible Emby, Jellyfin or Plex players directly from the drawer (#17).

## 1.5.0 - 2026-12-16

### Features
- Show embymedia sessions, filter Home to available titles and open available editions via Seerr playback links (#15).

## 1.4.1 - 2026-12-15

### Fixes

- Calendar: the Agenda view is now called « График » in Bulgarian and « Tidsplan » in Danish, instead of words meaning a meeting agenda.

## 1.4.0 - 2026-12-14

### Features

- Calendar: switch between Month, Week and a poster-based Agenda, filter by media type and browse up to 90 days (14 by default). The panel remembers the view per user in this browser and looks up missing artwork via Seerr.

## 1.3.0 - 2026-12-14

### Features

- Home: **All**, **Films** and **Series** show their titles at once (Films and Series did nothing without a genre or a platform); **All** brings the carousels back (#10)
- Home: a **ranking** to browse by — Popular, Trending today, Trending this week, Top rated (100+ votes), Recently released, Coming soon — for films and series; the trends take no genre nor platform (Seerr's), so their filters hide (#10)
- Home: the genre and the platform folded under **Filters** with the number picked, each one shown as a pill to remove it (#10)
- Posters: the **TMDB rating** in a corner (no extra request) (#10)

### Fixes

- Home: **More** stays while Seerr has pages left (it could vanish early for someone with an age limit), and an answer that comes back after another choice is dropped (#10)

## 1.2.0 - 2026-12-13

### Features

- Downloads: a **Recent history** for the administrators under the queue — the last 50 jobs SABnzbd and NZBGet finished (SABnzbd's history and archive merged), grouped by day, with time, size, **Completed** / **Failed** and the failure's reason (on its own line on a phone), a **N failed** pill, the first 10 then **Show more** (#8). Read from each client's API with the address and key of its Home Assistant integration, server-side; a client that can't be read is named and the others still show

## 1.1.1 - 2026-12-13

### Fixes

- Posters: the image proxy reads TMDB's answer up to its end, so a poster is no longer served (and kept a week by the browser) cut off with a gray area below

## 1.1.0 - 2026-12-13

### Features
- New icon, in the shared style of the ha-* integrations: a rounded tile in the colour of its family, a white pictogram that says what it does and a round badge for the detail (mdi:movie-open-play + mdi:plus). The sidebar entry now shows `mdi:movie-open-play` (was `mdi:television-play`), the same pictogram as the icon.

## 1.0.1 - 2026-12-13

### Fixes

- Phones: the Settings tab's account and age limit side by side under each user's name; no header search button on Home while its search bar is in view
- Parental control: a user with an age limit no longer sees the Calendar and Downloads tabs, whose titles (from the *arr apps and the download clients) can't be rated

## 1.0.0 - 2026-12-13

### Features

- First version: a sidebar panel for the whole media server, with Home (search, now playing, the Seerr carousels), a title's page and its request, Requests (approve and decline), Calendar, Downloads, Server and Settings
- Seerr (Overseerr, Jellyseerr) through its own connection: search, discover lists, titles' details, requests with the server, quality profile, root folder and 4K, approve and decline
- Each Home Assistant user linked to their Seerr account; who may request (everyone or the administrators)
- Streams, upcoming, queues, transfers, speeds, disks, libraries and connections read from the integrations already in Home Assistant
- Actions `media_hub.request`, `media_hub.approve_request` and `media_hub.decline_request`; sensors for the pending requests, the streams and the downloads; a badge on the sidebar item
- Browsing by genre and streaming platform, "You may also like" and people's pages
- Requests: "Mine" with the quota left; administrators edit, retry and delete requests
- Problems reported from a title (Seerr issues) and an Issues tab to resolve or reopen them
- Parental control: an age limit per user
- Events `media_hub_request_created`, `media_hub_request_approved`, `media_hub_request_declined` and `media_hub_available`; the person who asked is told on their phones
- Seerr's webhook for instant updates; `calendar.media_hub_upcoming`; `binary_sensor.media_hub_low_disk_space` with its threshold; pause and resume of Transmission transfers
- Posters served through Home Assistant; 22 languages
