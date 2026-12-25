---
title: For administrators
order: 7
icon: mdiShieldAccountOutline
subtitle: Approve and manage requests, and set Media Hub up for the family.
---

> [!SUMMARY]
> Approve or decline in **Requests**, fix what failed, resolve the **Issues**. In **Settings**: who may request, each person's Seerr account and age limit, the notifications, the disk alert and Seerr's webhook.

Everyone can browse, request, follow requests and report problems. What follows is for Home Assistant's **administrators** only.

## Approve and decline

In **Requests**, a pending request carries **Approve** and **Decline**. Declining asks first (*Decline “Red Canyon”?*). The **Requests** tab's badge counts what waits for you, and so does the sidebar. The pill at the top of the panel opens the pending ones.

On a title's page, **Advanced** chooses the **Server** (Radarr or Sonarr), the **Quality profile**, the **Root folder** (with its free space) and **Request in 4K** before requesting.

## Manage a request

Next to each request:

- **Edit** (pencil): for a pending, approved or failed request — the seasons, the server, the quality profile, the root folder.
- **Retry**: a failed request is sent to Sonarr or Radarr again.
- **Delete** (bin): removes the request, after a confirmation.

## Settings

![The Settings tab](shot:panel-settings|700)

| Setting | Default | What it does |
|---|---|---|
| **Who may request** | Everyone | **Everyone**, or **Administrators only**. Approving and declining stay the administrators' |
| **Days ahead in Calendar** | 14 | From 1 to 90. Enable the Sonarr calendar for more than 30 days. |
| **Tell the person who asked** | On | A notification when their request is approved, declined or available |
| **Header on phones** | Normal | Tall: a 118 px header on phones, with each tab's scene under its title and the buttons |
| **Low disk space alert** | 0 (off) | In GB: under it, a folder shows in red and `binary_sensor.media_hub_low_disk_space` turns on |
| **Seerr accounts** | none | Each user's Seerr account and age limit |
| **Seerr webhook** | — | The URL to paste into Seerr |

Click **Save** after a change.

### Seerr accounts

Each user requests **as their Seerr account**, with its permissions: auto-approval, quotas. The users left unlinked request as **Everyone else** — pick a shared account there, or **No one** to stop them requesting. An unlinked user who can't request sees *Your account isn't linked to a Seerr account yet*.

> [!WARNING]
> A user who isn't an administrator never requests as the API key's account: that account is Seerr's administrator, and its requests are approved at once.

### Age limits

Per user who isn't an administrator: **No limit**, **0+**, **6+**, **10+**, **12+**, **14+**, **16+** or **18+**. The titles rated above it, and adult titles, disappear from their carousels, search, browsing, people's pages, **Requests** and **Issues**, and can't be requested, opened or played. They don't get the **Calendar** and **Downloads** tabs, nor see what is **playing now**.

The rating used is the one of Home Assistant's country (*Settings → System → General*), then the United States', then the highest known.

> [!NOTE]
> A title **without any rating** stays visible: many small titles have none.

> [!WARNING]
> The limit applies to Media Hub's panel and search. Home Assistant's own **Calendar** page still shows every title coming up, through `calendar.media_hub`: disable that entity if it matters.

> [!EXAMPLE]
> Your 11-year-old: **10+**. *The Quiet Signal* (14+) isn't shown to them; a 10+ animation is.

### Instant updates: Seerr's webhook

Media Hub reads everything again every minute. To follow Seerr's changes at once:

1. In **Settings → Seerr webhook**, click **Copy**.
2. In Seerr: **Settings → Notifications → Webhook**, turn it on, paste the URL as the **Webhook URL**, tick the notification types (request pending, approved, available, issue…), **Save**.

Seerr's message itself isn't read: it only tells Media Hub to read Seerr again, a few seconds later.

> [!TIP]
> The URL starts with your Home Assistant's address. Only a path (`/api/webhook/…`)? Set the address in *Settings → System → Network*.
