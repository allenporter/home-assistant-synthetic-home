"""Number platform for Synthetic Home."""

from homeassistant.components.number import (
    DOMAIN as NUMBER_DOMAIN,
    NumberDeviceClass,
    NumberEntity,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from synthetic_home.common import StateValue

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "device_class",
    "mode",
    "native_value",
    "native_min_value",
    "native_max_value",
    "native_step",
    "native_unit_of_measurement",
}


def _parse_float(name: str, value: StateValue) -> float:
    """Parse a numeric attribute or state value, rejecting booleans."""
    if isinstance(value, bool):
        raise TypeError(f"Expected numeric value for '{name}', got '{value}'")
    return float(value)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up number platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeNumber(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == NUMBER_DOMAIN
    )


class SyntheticHomeNumber(SyntheticEntity, NumberEntity):
    """synthetic_home number class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        device_class: NumberDeviceClass | str | None = None,
        mode: NumberMode | str | None = None,
        native_value: StateValue | None = None,
        native_min_value: StateValue | None = None,
        native_max_value: StateValue | None = None,
        native_step: StateValue | None = None,
        native_unit_of_measurement: str | None = None,
    ) -> None:
        """Initialize SyntheticHomeNumber."""
        super().__init__(entity)
        if device_class is not None:
            self._attr_device_class = NumberDeviceClass(device_class)
        if mode is not None:
            self._attr_mode = NumberMode(mode)
        raw_value = native_value if native_value is not None else state
        if raw_value is not None and raw_value not in (
            STATE_UNKNOWN,
            STATE_UNAVAILABLE,
        ):
            self._attr_native_value = _parse_float(
                "native_value" if native_value is not None else "state",
                raw_value,
            )
        if native_min_value is not None:
            self._attr_native_min_value = _parse_float(
                "native_min_value", native_min_value
            )
        if native_max_value is not None:
            self._attr_native_max_value = _parse_float(
                "native_max_value", native_max_value
            )
        if native_step is not None:
            self._attr_native_step = _parse_float("native_step", native_step)
        if native_unit_of_measurement is not None:
            self._attr_native_unit_of_measurement = native_unit_of_measurement

    async def async_set_native_value(self, value: float) -> None:
        """Update the current value."""
        self._attr_native_value = value
        self.async_write_ha_state()
