"""Update platform for Synthetic Home."""

from typing import Any

from homeassistant.components.update import (
    DOMAIN as UPDATE_DOMAIN,
    UpdateDeviceClass,
    UpdateEntity,
    UpdateEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from synthetic_home.common import StateValue

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "device_class",
    "installed_version",
    "latest_version",
    "release_summary",
    "supported_features",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up update platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeUpdate(
            entity,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == UPDATE_DOMAIN
    )


class SyntheticHomeUpdate(SyntheticEntity, UpdateEntity):
    """synthetic_home update class."""

    def __init__(
        self,
        entity: ParsedEntity,
        *,
        device_class: UpdateDeviceClass | str | None = None,
        installed_version: StateValue | None = None,
        latest_version: StateValue | None = None,
        release_summary: StateValue | None = None,
        supported_features: UpdateEntityFeature | None = None,
    ) -> None:
        """Initialize SyntheticHomeUpdate."""
        super().__init__(entity)
        if device_class is not None:
            self._attr_device_class = UpdateDeviceClass(device_class)
        if installed_version is not None:
            self._attr_installed_version = str(installed_version)
        if latest_version is not None:
            self._attr_latest_version = str(latest_version)
        if release_summary is not None:
            self._attr_release_summary = str(release_summary)
        if supported_features is not None:
            self._attr_supported_features = UpdateEntityFeature(0) | supported_features

    async def async_install(
        self, version: str | None, backup: bool, **kwargs: Any
    ) -> None:
        """Install an update by setting installed_version (backup is ignored)."""
        self._attr_installed_version = (
            version if version is not None else self.latest_version
        )
        self.async_write_ha_state()
