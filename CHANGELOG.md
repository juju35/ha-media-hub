# Changelog

## 1.0.0 - 2026-12-13

### Features

- First version: a sidebar panel for the whole media server, with Home (search, now playing, the Seerr carousels), a title's page and its request, Requests (approve and decline), Calendar, Downloads, Server and Settings
- Seerr (Overseerr, Jellyseerr) through its own connection: search, discover lists, titles' details, requests with the server, quality profile, root folder and 4K, approve and decline
- Each Home Assistant user linked to their Seerr account; who may request (everyone or the administrators)
- Streams, upcoming, queues, transfers, speeds, disks, libraries and connections read from the integrations already in Home Assistant
- Actions `media_hub.request`, `media_hub.approve_request` and `media_hub.decline_request`; sensors for the pending requests, the streams and the downloads; a badge on the sidebar item
- Posters served through Home Assistant; 22 languages
