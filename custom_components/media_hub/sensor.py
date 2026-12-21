"""Four counts, for the automations, the sidebar badge and the panel (which reloads when they change): the requests
waiting for an administrator, the streams playing now, the downloads in progress and the open Seerr issues."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import MediaHubEntity
from .hub import MediaHub


@dataclass(frozen=True, kw_only=True)
class MediaHubSensorDescription(SensorEntityDescription):
    attr: str


SENSORS = (
    MediaHubSensorDescription(key="pending_requests", translation_key="pending_requests", attr="pending"),
    MediaHubSensorDescription(key="streams", translation_key="streams", attr="streaming"),
    MediaHubSensorDescription(key="downloads", translation_key="downloads", attr="downloading"),
    MediaHubSensorDescription(key="open_issues", translation_key="open_issues", attr="open_issues"),
)


async def async_setup_entry(hass: HomeAssistant, entry: Any, async_add_entities: AddEntitiesCallback) -> None:
    hub: MediaHub = entry.runtime_data
    async_add_entities(MediaHubSensor(hub, d) for d in SENSORS)


class MediaHubSensor(MediaHubEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    # The stamp changes with every refresh that changed something: not worth keeping in the history.
    _unrecorded_attributes = frozenset({"media_hub", "stamp"})

    def __init__(self, hub: MediaHub, description: MediaHubSensorDescription) -> None:
        super().__init__(hub, description.key)
        self.entity_description = description
        self._attr_translation_key = description.translation_key

    @property
    def native_value(self) -> int:
        return int(getattr(self.hub, self.entity_description.attr))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "pending_requests":
            return None
        # Found by the panel and the badge by this attribute (whatever the entity id became).
        return {"media_hub": True, "stamp": self.hub.stamp}
