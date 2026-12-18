---
title: Getting started
order: 2
icon: mdiRocketLaunchOutline
subtitle: Install Media Hub, connect Seerr, link the family.
---

> [!SUMMARY]
> Install, add the integration with Seerr's address and API key, link each person to their Seerr account. Ten minutes.

## Before you begin

You need:

- **Home Assistant 2024.12** or newer
- The integrations of your media server **already set up in Home Assistant**: Jellyfin, Plex, Emby or Music Assistant, and if you have them Sonarr, Radarr, Lidarr, Tautulli, qBittorrent, Transmission, Deluge, SABnzbd or NZBGet. Media Hub reads them; it doesn't replace them.
- To browse and request: **Seerr** (Overseerr or Jellyseerr), its address and its **API key** (*Seerr → Settings → General → API Key*)

> [!NOTE]
> Seerr is optional. Without it, the panel still shows what is playing, coming up and downloading, and the Server tab.

## 1. Install

<p><a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&amp;repository=ha-media-hub&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Add to the Marketplace" width="230" height="40"></a></p>

Click the button, then **Install**, and **restart Home Assistant**. Without the button: **Settings → Marketplace → Add from link**, add `https://github.com/juju35/ha-media-hub` as an **Integration**.

## 2. Add the integration

<p><a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=media_hub"><img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add integration" width="230" height="40"></a></p>

Or **Settings → Devices and services → Add integration → Media Hub**. Fill in:

- **Seerr address**, for example `http://192.168.1.10:5055`
- **Seerr API key**
- **Check the SSL certificate**: turn it off only for a self-signed certificate

Leave both empty to add Seerr later (**Configure** on the integration). A **Media Hub** entry appears in the sidebar.

## 3. Link the family to their Seerr accounts

Open **Media Hub → Settings → Seerr accounts**. For each Home Assistant user, pick their Seerr account: their requests are made in their name, with that account's permissions (auto-approval, limits).

- **Everyone else** is the account used by the users you leave unlinked — a shared *Family* account, for example. With **No one** there, they can't request.
- A user with an **age limit**? Pick it in the same row (see [For administrators](administrators.md#age-limits)).

Click **Save**.

![The Settings tab](shot:panel-settings|700)

## 4. Try it

On **Home**, search a title, open it and tap **Request**. Then open **Requests**: it is there, with its status.

> [!TIP]
> Paste the **Seerr webhook** URL shown in Settings into Seerr: the panel then follows each change at once instead of every minute. See [For administrators](administrators.md#instant-updates-seerrs-webhook).
