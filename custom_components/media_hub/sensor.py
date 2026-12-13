"""Three counts, for the automations, the sidebar badge and the panel (which reloads when they change): the requests
waiting for an administrator, the streams playing now and the downloads in progress."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, SIGNAL_UPDATED, TITLE, VERSION
from .hub import MediaHub


@dataclass(frozen=True, kw_only=True)
class MediaHubSensorDescription(SensorEntityDescription):
    attr: str


SENSORS = (
    MediaHubSensorDescription(key="pending_requests", translation_key="pending_requests", attr="pending"),
    MediaHubSensorDescription(key="streams", translation_key="streams", attr="streaming"),
    MediaHubSensorDescription(key="downloads", translation_key="downloads", attr="downloading"),
)


async def async_setup_entry(hass: HomeAssistant, entry: Any, async_add_entities: AddEntitiesCallback) -> None:
    hub: MediaHub = entry.runtime_data
    async_add_entities(MediaHubSensor(hub, d) for d in SENSORS)


class MediaHubSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    # The stamp changes with every refresh that changed something: not worth keeping in the history.
    _unrecorded_attributes = frozenset({"media_hub", "stamp"})

    def __init__(self, hub: MediaHub, description: MediaHubSensorDescription) -> None:
        self.hub = hub
        self.entity_description = description
        self._attr_translation_key = description.translation_key
        self._attr_unique_id = f"{hub.entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, hub.entry.entry_id)},
            name=TITLE,
            manufacturer="juju35",
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATED, self._updated))

    @callback
    def _updated(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> int:
        return int(getattr(self.hub, self.entity_description.attr))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "pending_requests":
            return None
        # Found by the panel and the badge by this attribute (whatever the entity id became).
        return {"media_hub": True, "stamp": self.hub.stamp}
