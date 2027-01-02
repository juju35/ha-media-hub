---
title: Troubleshooting
order: 10
icon: mdiLifebuoy
subtitle: The usual questions, and what to do.
---

> [!SUMMARY]
> Most answers are in the **Server** tab (is each app connected?) and in **Settings** (is the user linked to a Seerr account?). Below, the usual cases.

## Home shows no carousels

Seerr isn't set up, or can't be reached. The page says which:

- *Browse and request with Seerr*: add its address and API key — **Settings → Devices and services → Media Hub → Configure**.
- *Seerr can't be reached*: check the address, and that Seerr runs.
- *Seerr refused the API key*: copy it again from *Seerr → Settings → General → API Key*. Home Assistant also shows it in *Settings → System → Repairs* until the key works again.

## I can't request

- *Your account isn't linked to a Seerr account yet*: an administrator links you in **Settings → Seerr accounts**, or picks an account for **Everyone else**.
- **Who may request** is set to **Administrators only**.
- The title is beyond your **age limit**: *Not available for your age*.
- The title is already **Available** or **Pending**: no need to ask again.
- Your **quota** is used up: wait, or ask an administrator.

## I don't see Open in… or Play on…

- The title isn't **Available** yet, or is beyond your **age limit**.
- **Open in…** needs Seerr to supply a web link for that title.
- **Play on…** needs Seerr to know the item's Plex, Jellyfin or Emby ID, and an online Jellyfin, Plex or Emby player in Home Assistant that supports playback and that your user is allowed to control.

## A tab or a part is empty

Media Hub reads the integrations of Home Assistant: an app missing there is missing here. Check **Server → Services**: each one should say **Connected**. Nothing in **Calendar**? Sonarr, Radarr or Lidarr's integration isn't set up, or has nothing in the next days.

## The recent history says it could not be read

Media Hub reads SABnzbd's and NZBGet's history with the address and key of their integration. Check that the integration works (*Settings → Devices and services*) and that Home Assistant can reach the client; the other client's history still shows.

## There is no Calendar or Downloads tab

Your account has an **age limit**: those tabs are hidden, and so is what is playing: their titles can't be rated.

## I'm not told when my request is ready

- An administrator turned **Tell the person who asked** off.
- Your Home Assistant account isn't linked to your Seerr account (**Everyone else** isn't enough: the message wouldn't know who you are).
- Your person in *Settings → People* isn't linked to your user, or your phone's Companion app isn't linked to your person.

## My Harmony Hub's activities don't show

- The hub must be set up in Home Assistant (*Settings → Devices and services → Logitech Harmony Hub*).
- Its `remote` entity must be neither disabled nor hidden: hide it to keep the activities out of the panel.
- They show on **Home**, not among the results of a search or of a filter.

## The panel updates late

It reads everything every minute; the refresh button at the top reads again at once. For instant updates, set up [Seerr's webhook](administrators.md#instant-updates-seerrs-webhook).

## The webhook shows only a path

Home Assistant doesn't know its own address: set it in *Settings → System → Network*, then reload Media Hub.

## The low disk space alert never turns on

Its threshold is **0**, which turns it off: set a number of GB in **Settings → Low disk space alert**.

## Still stuck?

Download the diagnostics (*Settings → Devices and services → Media Hub → ⋮ → Download diagnostics*: the address and the key are hidden) and open an [issue](https://github.com/juju35/ha-media-hub/issues).
