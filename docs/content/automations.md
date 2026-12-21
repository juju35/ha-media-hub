---
title: Automations
order: 8
icon: mdiRobotOutline
subtitle: Actions, events and entities for your automations and dashboards.
---

> [!SUMMARY]
> Request, approve or decline from an automation and search, with four **actions**; react to a request with four **events**; show the counts, the calendar and the alerts with the **entities**.

## Actions

| Action | What it does |
|---|---|
| `media_hub.request` | Requests a title: `media_type` (`movie` or `tv`), `tmdb_id`, and optionally `seasons`, `is_4k`, `server_id`, `profile_id`, `root_folder` |
| `media_hub.approve_request` | Approves a pending request: `request_id` |
| `media_hub.decline_request` | Declines a pending request: `request_id` |
| `media_hub.search` | Searches Seerr: `query`, and optionally `language`. Returns `results`, each with its `id` (the `tmdb_id` to request), `type`, `title`, `year` and `status` |

The first three are for automations, scripts and administrators. Anyone can search: a user with an **age limit** only gets the titles they may see.

> [!EXAMPLE]
> Search, then request the first result:
>
> ```yaml
> actions:
>   - action: media_hub.search
>     data:
>       query: Glass Garden
>     response_variable: found
>   - if: "{{ found.results | count > 0 }}"
>     then:
>       - action: media_hub.request
>         data:
>           media_type: "{{ found.results[0].type }}"
>           tmdb_id: "{{ found.results[0].id }}"
> ```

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

Media Hub fires an event each time it sees a request move on:

- someone asks for a title: `media_hub_request_created`;
- it is approved, by an administrator or by Seerr itself: `media_hub_request_approved`;
- it is turned down: `media_hub_request_declined`;
- the title can be watched: `media_hub_available`.

Each one carries the request's `request_id`, its `title`, `media_type` and `tmdb_id`, who asked (`requested_by`) and its `status`.

> [!EXAMPLE]
> Announce new films in the living room, but only in the evening:
>
> ```yaml
> triggers:
>   - trigger: event
>     event_type: media_hub_available
>     event_data:
>       media_type: movie
> conditions:
>   - condition: time
>     after: "18:00:00"
> actions:
>   - action: tts.speak
>     target:
>       entity_id: tts.home_assistant_cloud
>     data:
>       media_player_entity_id: media_player.living_room
>       message: "New film tonight: {{ trigger.event.data.title }}"
> ```

> [!NOTE]
> Nothing is fired for what was already there when Home Assistant started.

## Entities

| Entity | What it shows |
|---|---|
| `sensor.media_hub_pending_requests` | Requests waiting for an administrator |
| `sensor.media_hub_streams` | Streams playing now |
| `sensor.media_hub_downloads` | Items downloading |
| `sensor.media_hub_open_issues` | Problems reported and still open |
| `calendar.media_hub_upcoming` | What is coming up, for a calendar card |
| `binary_sensor.media_hub_low_disk_space` | On when a folder is under the low disk space threshold |
| `binary_sensor.media_hub_service_problem` | On when an app can't be reached or Seerr doesn't answer (`services` lists them) |

> [!TIP]
> With [ha-media-server-card](https://github.com/juju35/ha-media-server-card), the card's approve and decline buttons can call `media_hub.approve_request` and `media_hub.decline_request`: see the [README](https://github.com/juju35/ha-media-hub#actions).
