---
title: Requesting
order: 4
icon: mdiPlusCircleOutline
subtitle: Ask for a film or a series, and follow it until it's ready.
---

> [!SUMMARY]
> Open a title, tap **Request** (for a series, tick the seasons first). Follow it in **Requests**: *Pending*, then *Approved*, *Downloading*, *Available*. You can be told on your phone when it's ready.

## Make a request

1. Open the title's page (from Home, the search or a person's page).
2. For a series, tick the **Seasons** you want — or **All seasons**. The seasons already on the server are ticked and locked.
3. Tap **Request**.

The request goes to Seerr **in your name**, with your Seerr account's permissions: it may be approved at once (auto-approval) or wait for an administrator.

> [!NOTE]
> No **Request** button? The title is already available, or already asked for, or your account can't request — see [Troubleshooting](troubleshooting.md#i-cant-request).

## Follow your requests

The **Requests** tab lists every request, newest first, with who asked and when.

![The Requests tab](shot:panel-requests|700)

The chips filter the list: **All**, **Mine**, **Pending**, **Approved**, **Downloading**, **Available**, **Declined** (and **Failed** when there is one).

> [!EXAMPLE]
> Tap **Mine** to see only what you asked for, with your remaining quota right above the list.

| Status | What it means |
|---|---|
| **Pending** | Waiting for an administrator |
| **Approved** | Sent to Sonarr or Radarr, the download will start |
| **Downloading** | On its way |
| **Available** | Ready to watch |
| **Declined** | An administrator said no |
| **Failed** | Sonarr or Radarr couldn't take it: an administrator can **Retry** |

## Your quota

When your Seerr account has a limit, **Your quota** shows above the list: *Films 7 of 10 left over 7 days*. Seerr sets it; ask an administrator to change it.

## Be told when it's ready

When an administrator turned on **Tell the person who asked**, you get a notification on your phone when your request is approved, declined or available:

> *“The Quiet Signal” is ready to watch.*

It needs your Home Assistant account linked to your Seerr account, and the Companion app on your phone.

> [!TIP]
> Also have [Notify Hub](https://github.com/juju35/ha-notify-hub)? The message goes through it, so it respects your quiet hours.
