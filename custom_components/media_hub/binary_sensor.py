"""Media Hub binary sensors: low disk space and service problems."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import MediaHubEntity
from .hub import MediaHub


async def async_setup_entry(hass: HomeAssistant, entry: Any, async_add_entities: AddEntitiesCallback) -> None:
    hub: MediaHub = entry.runtime_data
    async_add_entities([LowDiskSpace(hub), ServiceProblem(hub)])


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


class ServiceProblem(MediaHubEntity, BinarySensorEntity):
    _attr_translation_key = "service_problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, hub: MediaHub) -> None:
        super().__init__(hub, "service_problem")

    @property
    def is_on(self) -> bool:
        return bool(self.hub.problem_services)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"services": self.hub.problem_services}
