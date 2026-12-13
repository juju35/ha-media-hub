---
title: The other tabs
order: 6
icon: mdiViewDashboardOutline
subtitle: Calendar, Downloads and Server — what's coming, what's on its way, how the server is doing.
---

> [!SUMMARY]
> **Calendar**: the episodes, films and albums coming up. **Downloads**: what is downloading and how fast. **Server**: the streams, the storage, the libraries and whether each app is connected.

## Calendar

What Sonarr, Radarr and Lidarr expect in the next days (14 by default), by day: **Today**, **Tomorrow**, then the dates. An episode shows at its airing time, a film or an album on its day.

![The Calendar tab](shot:calendar|700)

## Downloads

At the top, each client's **Download speed**. Below, each item with its app, its progress and the time left: the Sonarr, Radarr and Lidarr queues, and the active transfers of qBittorrent and Transmission.

![The Downloads tab](shot:downloads|700)

The administrators can **Pause** and **Resume** a Transmission transfer.

### Recent history

Administrators also see, under the queue, what **SABnzbd** and **NZBGet** finished lately: the last 50 jobs, by day, each with its time, size and a **Completed** or **Failed** tag. A failed job shows its reason; the **N failed** pill next to the title counts them. The first 10 show, **Show more** opens the rest.

> [!EXAMPLE]
> Last night, *Glass Garden* failed in NZBGet: it shows under **Yesterday** with **Failed** and *FAILURE/PAR*, and the title reads **1 failed**.

> [!NOTE]
> Media Hub reads this history with the address and API key of the SABnzbd and NZBGet integrations: nothing to set up. qBittorrent, Transmission and Deluge have no history here.

## Server

- Four counters: **Streams**, **Pending requests**, **Downloading**, **Free space**.
- **Streams**: who watches what, with Tautulli's *direct play*, *direct stream* or *transcode* and the bandwidth.
- **Storage**: each folder's free space. A folder under the *low disk space* threshold shows in red with **Low space**.
- **Libraries**: how many films, series and albums.
- **Services**: each media integration, **Connected**, **Reconnecting** or **Not working**.

![The Server tab](shot:server|700)

> [!NOTE]
> Each part shows only what Home Assistant has: no Tautulli, no transcode figures; no download client, no transfers.

> [!NOTE]
> A user with an **age limit** doesn't get the **Calendar** and **Downloads** tabs: their titles come from Sonarr, Radarr and the download clients, which give no age rating.
