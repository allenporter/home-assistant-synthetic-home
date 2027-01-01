"""Humidifier platform for Synthetic Home."""

from typing import Any

from homeassistant.components.humidifier import (
    DOMAIN as HUMIDIFIER_DOMAIN,
    HumidifierAction,
    HumidifierDeviceClass,
    HumidifierEntity,
    HumidifierEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from synthetic_home.common import StateValue

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "device_class",
    "supported_features",
    "is_on",
    "target_humidity",
    # Home Assistant exports target_humidity under the "humidity" state attribute.
    "humidity",
    "current_humidity",
    "min_humidity",
    "max_humidity",
    "mode",
    "available_modes",
    "action",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up humidifier platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticHomeHumidifier(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == HUMIDIFIER_DOMAIN
    )


class SyntheticHomeHumidifier(SyntheticEntity, HumidifierEntity):
    """Representation of a synthetic humidifier entity."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        device_class: HumidifierDeviceClass | None = None,
        supported_features: HumidifierEntityFeature | None = None,
        is_on: bool | None = None,
        target_humidity: float | None = None,
        humidity: float | None = None,
        current_humidity: float | None = None,
        min_humidity: float | None = None,
        max_humidity: float | None = None,
        mode: str | None = None,
        available_modes: list[str] | None = None,
        action: HumidifierAction | None = None,
    ) -> None:
        """Initialize the humidifier entity."""
        super().__init__(entity)
        self._attr_device_class = device_class
        if supported_features is not None:
            self._attr_supported_features = (
                HumidifierEntityFeature(0) | supported_features
            )
        if state is not None:
            # PyYAML + mashumaro coerce unquoted on/off/true/false to "True"/"False".
            if isinstance(state, bool):
                self._attr_is_on = state
            elif state in ("on", "True"):
                self._attr_is_on = True
            elif state in ("off", "False"):
                self._attr_is_on = False
        if is_on is not None:
            self._attr_is_on = is_on
        if target_humidity is not None:
            self._attr_target_humidity = target_humidity
        elif humidity is not None:
            self._attr_target_humidity = humidity
        self._attr_current_humidity = current_humidity
        if min_humidity is not None:
            self._attr_min_humidity = min_humidity
        if max_humidity is not None:
            self._attr_max_humidity = max_humidity
        self._attr_mode = mode
        self._attr_available_modes = available_modes
        self._attr_action = action

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the humidifier on."""
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the humidifier off."""
        self._attr_is_on = False
        self.async_write_ha_state()

    async def async_set_humidity(self, humidity: int) -> None:
        """Set new target humidity."""
        self._attr_target_humidity = humidity
        self.async_write_ha_state()

    async def async_set_mode(self, mode: str) -> None:
        """Set new mode."""
        self._attr_mode = mode
        self.async_write_ha_state()
