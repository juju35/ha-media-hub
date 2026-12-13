---
title: Automations
order: 8
icon: mdiRobotOutline
subtitle: Actions, events and entities for your automations and dashboards.
---

> [!SUMMARY]
> Request, approve or decline from an automation with three **actions**; react to a request with four **events**; show the counts, the calendar and the disk alert with the **entities**.

## Actions

| Action | What it does |
|---|---|
| `media_hub.request` | Requests a title: `media_type` (`movie` or `tv`), `tmdb_id`, and optionally `seasons`, `is_4k`, `server_id`, `profile_id`, `root_folder` |
| `media_hub.approve_request` | Approves a pending request: `request_id` |
| `media_hub.decline_request` | Declines a pending request: `request_id` |

They are for automations, scripts and administrators.

> [!EXAMPLE]
> Approve from the notification of a new request:
>
> ```yaml
> triggers:
>   - trigger: event
>     event_type: media_hub_request_created
> actions:
>   - action: notify.mobile_app_my_phone
>     data:
>       message: "{{ trigger.event.data.requested_by }} asks for {{ trigger.event.data.title }}"
>       data:
>         actions:
>           - action: "APPROVE_{{ trigger.event.data.request_id }}"
>             title: Approve
> ```
>
> and a second automation, on the `mobile_app_notification_action` event, calls `media_hub.approve_request` with that `request_id`.

## Events

Fired when a reading finds a change, with `request_id`, `title`, `media_type`, `tmdb_id`, `requested_by` and `status`:

| Event | When |
|---|---|
| `media_hub_request_created` | A new request |
| `media_hub_request_approved` | A request approved, by hand or automatically |
| `media_hub_request_declined` | A request declined |
| `media_hub_available` | A requested title is available |

> [!EXAMPLE]
> Say it on the living-room TV:
>
> ```yaml
> triggers:
>   - trigger: event
>     event_type: media_hub_available
> actions:
>   - action: notify.living_room_tv
>     data:
>       message: "{{ trigger.event.data.title }} is ready to watch"
> ```

> [!NOTE]
> Nothing is fired for what was already there when Home Assistant started.

## Entities

| Entity | What it shows |
|---|---|
| `sensor.media_hub_pending_requests` | Requests waiting for an administrator |
| `sensor.media_hub_streams` | Streams playing now |
| `sensor.media_hub_downloads` | Items downloading |
| `calendar.media_hub_upcoming` | What is coming up, for a calendar card |
| `binary_sensor.media_hub_low_disk_space` | On when a folder is under the low disk space threshold |

> [!TIP]
> With [ha-media-server-card](https://github.com/juju35/ha-media-server-card), the card's approve and decline buttons can call `media_hub.approve_request` and `media_hub.decline_request`: see the [README](https://github.com/juju35/ha-media-hub#actions).
