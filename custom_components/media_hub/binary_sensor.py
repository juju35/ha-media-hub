"""binary_sensor.media_hub_low_disk_space: on when a folder the apps store into has less free space than the alert
threshold of the settings (off, and no alert, when the threshold is 0)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import MediaHubEntity
from .hub import MediaHub


async def async_setup_entry(hass: HomeAssistant, entry: Any, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([LowDiskSpace(entry.runtime_data)])


class LowDiskSpace(MediaHubEntity, BinarySensorEntity):
    _attr_translation_key = "low_disk_space"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, hub: MediaHub) -> None:
        super().__init__(hub, "low_disk_space")

    @property
    def is_on(self) -> bool:
        return bool(self.hub.low_disks())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "threshold_gb": self.hub.disk_alert,
            "folders": [f"{d.get('path')}: {d.get('free')} {d.get('unit')}" for d in self.hub.low_disks()],
        }
