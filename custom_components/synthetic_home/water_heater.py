"""Water heater platform for Synthetic Home."""

from dataclasses import replace
from typing import Any

from homeassistant.components.water_heater import (
    ATTR_AWAY_MODE,
    ATTR_OPERATION_MODE,
    ATTR_TARGET_TEMP_HIGH,
    ATTR_TARGET_TEMP_LOW,
    DOMAIN as WATER_HEATER_DOMAIN,
    STATE_ECO,
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.const import ATTR_TEMPERATURE, STATE_OFF, STATE_ON, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from synthetic_home.common import StateValue

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "supported_features",
    "temperature_unit",
    "unit_of_measurement",
    "current_temperature",
    "target_temperature",
    "target_temperature_high",
    "target_temperature_low",
    "current_operation",
    "operation_list",
    "is_away_mode_on",
}
DEFAULT_TEMPERATURE_UNIT = UnitOfTemperature.FAHRENHEIT
ATTRIBUTE_MAP = {
    ATTR_TEMPERATURE: "target_temperature",
    ATTR_TARGET_TEMP_HIGH: "target_temperature_high",
    ATTR_TARGET_TEMP_LOW: "target_temperature_low",
    ATTR_OPERATION_MODE: "current_operation",
    ATTR_AWAY_MODE: "is_away_mode_on",
}


def map_attributes(entity: ParsedEntity) -> dict[str, Any]:
    """Convert attributes from Home Assistant exports to constructor arguments."""
    mapped: dict[str, Any] = {}
    for key, value in entity.attributes.items():
        target_key = ATTRIBUTE_MAP.get(key, key)
        # Prefer canonical keys over exported aliases regardless of YAML order.
        if key != target_key and target_key in entity.attributes:
            continue
        if key == ATTR_AWAY_MODE and value is not None:
            value = cv.boolean(value)
        mapped[target_key] = value
    return filter_attributes(replace(entity, attributes=mapped), SUPPORTED_ATTRIBUTES)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up water heater platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticHomeWaterHeater(
            entity,
            state=entity.state,
            **map_attributes(entity),
        )
        for entity in synthetic_home.entities
        if entity.platform == WATER_HEATER_DOMAIN
    )


class SyntheticHomeWaterHeater(SyntheticEntity, WaterHeaterEntity):
    """Representation of a synthetic water heater device."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        supported_features: WaterHeaterEntityFeature | None = None,
        temperature_unit: str | None = None,
        unit_of_measurement: str | None = None,
        current_temperature: float | None = None,
        target_temperature: float | None = None,
        target_temperature_high: float | None = None,
        target_temperature_low: float | None = None,
        current_operation: str | None = None,
        operation_list: list[str] | None = None,
        is_away_mode_on: bool | None = None,
    ) -> None:
        """Initialize the water heater device."""
        super().__init__(entity)
        if supported_features is not None:
            self._attr_supported_features = (
                WaterHeaterEntityFeature(0) | supported_features
            )
        self._attr_native_temperature_unit = (
            temperature_unit or unit_of_measurement or DEFAULT_TEMPERATURE_UNIT
        )
        self._attr_native_current_temperature = current_temperature
        self._attr_native_target_temperature = target_temperature
        self._attr_native_target_temperature_high = target_temperature_high
        self._attr_native_target_temperature_low = target_temperature_low
        self._attr_current_operation = (
            str(state) if state is not None else current_operation
        )
        self._attr_operation_list = operation_list
        self._attr_is_away_mode_on = is_away_mode_on

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is not None:
            self._attr_native_target_temperature = temperature
        if (operation_mode := kwargs.get(ATTR_OPERATION_MODE)) is not None:
            self._attr_current_operation = operation_mode
        self.async_write_ha_state()

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """Set new operation mode."""
        self._attr_current_operation = operation_mode
        self.async_write_ha_state()

    async def async_turn_away_mode_on(self) -> None:
        """Turn away mode on."""
        self._attr_is_away_mode_on = True
        self.async_write_ha_state()

    async def async_turn_away_mode_off(self) -> None:
        """Turn away mode off."""
        self._attr_is_away_mode_on = False
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the water heater on."""
        if self._attr_operation_list and STATE_ECO not in self._attr_operation_list:
            self._attr_current_operation = next(
                (op for op in self._attr_operation_list if op != STATE_OFF),
                STATE_ON,
            )
        else:
            self._attr_current_operation = STATE_ECO
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the water heater off."""
        self._attr_current_operation = STATE_OFF
        self.async_write_ha_state()
