---
title: The other tabs
order: 6
icon: mdiViewDashboardOutline
subtitle: Calendar, Downloads and Server — what's coming, what's on its way, how the server is doing.
---

> [!SUMMARY]
> **Calendar**: the episodes, films and albums coming up. **Downloads**: what is downloading and how fast. **Server**: the streams, the storage, the libraries and whether each app is connected.

> [!TIP]
> Each tab's header sums it up: a line under the title, and a picture that follows your data. Downloads shows the progress of up to three items, Calendar the releases of the next four weeks, Server the storage used (in red when a disk is low).

## Calendar

What Sonarr, Radarr and Lidarr expect in the next days (14 by default). **Month** opens on larger screens, **Week** on phones. **Agenda** shows a chronological poster grid with the date and available time on each card. Undated releases appear last, marked **Later**. Your choice of view is saved for your user in this browser.

> [!EXAMPLE]
> Select **Week** to see all seven days side by side. On small screens, tap a date above the list to reach its releases. Choose **Series** to see the episodes and their airing times without leaving the week. **Today** returns to the current date. **All** clears the media filter.

Dimmed dates are outside the available period. In **Month**, weeks outside this period take less space on large screens. Each day shows up to two posters and a count of additional releases. The calendar reuses artwork from requests and Home, then looks up missing film and series posters through Seerr when configured. An icon and a short title stand in for missing or ambiguous artwork.

Tap a film or a series to open its page, when Media Hub knows for sure which title it is.

![The Calendar tab](shot:panel-calendar|700)

## Downloads

At the top, each client's **Download speed**. Below, each item with its app, its progress and the time left: the Sonarr, Radarr and Lidarr queues, and the active transfers of qBittorrent and Transmission.

![The Downloads tab](shot:panel-downloads|700)

The administrators can **Pause** and **Resume** a Transmission transfer, or SABnzbd as a whole, and turn the **Speed limit** of qBittorrent and Transmission on or off.

> [!EXAMPLE]
> A video call in the evening: tap **qBittorrent · Speed limit**, and tap it again afterwards.

### Recent history

Administrators also see, under the queue, what **SABnzbd** and **NZBGet** finished lately: the last 50 jobs, by day, each with its time, size and a **Completed** or **Failed** tag. A failed job shows its reason; the **N failed** button next to the title counts them, and shows only those. The first 10 show, **Show more** opens the rest.

> [!EXAMPLE]
> Last night, *Glass Garden* failed in NZBGet: it shows under **Yesterday** with **Failed** and *FAILURE/PAR*, and the title reads **1 failed**.

> [!NOTE]
> Media Hub reads this history with the address and API key of the SABnzbd and NZBGet integrations: nothing to set up. qBittorrent, Transmission and Deluge have no history here.

## Server

- Four counters: **Streams**, **Pending requests**, **Downloading**, **Free space**. Tap **Pending requests** or **Downloading** to open its tab.
- **Streams**: who watches or listens to what (with artist and album for music), and Tautulli's *direct play*, *direct stream* or *transcode* and bandwidth.
- **Storage**: each folder's free space. A folder under the *low disk space* threshold shows in red with **Low space**.
- **Libraries**: how many films, series and albums.
- **Services**: each media integration, **Connected**, **Reconnecting** or **Not working**.

![The Server tab](shot:panel-server|700)

> [!NOTE]
> Each part shows only what Home Assistant has: no Tautulli, no transcode figures; no download client, no transfers.

> [!NOTE]
> A user with an **age limit** doesn't get the **Calendar** and **Downloads** tabs: their titles come from Sonarr, Radarr and the download clients, which give no age rating. What is playing isn't shown to them either.
