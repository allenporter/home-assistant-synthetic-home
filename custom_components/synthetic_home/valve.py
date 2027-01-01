"""Valve platform for Synthetic Home."""

import logging

from homeassistant.core import HomeAssistant
from homeassistant.components.valve import (
    ValveEntity,
    ValveEntityFeature,
    DOMAIN as VALVE_DOMAIN,
)

from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from synthetic_home.common import StateValue

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = set(
    {
        "supported_features",
        "current_valve_position",
        "current_position",
        "is_closed",
        "is_closing",
        "is_opening",
        "reports_position",
    }
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up valve platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticValve(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == VALVE_DOMAIN
    )


class SyntheticValve(SyntheticEntity, ValveEntity):
    """synthetic_home valve class."""

    _attr_reports_position = False

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        supported_features: ValveEntityFeature | None = None,
        current_position: int | None = None,
        current_valve_position: int | None = None,
        is_closed: bool | None = None,
        is_closing: bool | None = None,
        is_opening: bool | None = None,
        reports_position: bool | None = None,
    ) -> None:
        """Initialize the SyntheticValve."""
        super().__init__(entity)
        if supported_features is not None:
            self._attr_supported_features = ValveEntityFeature(0) | supported_features
        self._attr_is_closed = state == "closed" or state is None
        if current_valve_position is not None:
            self._attr_current_valve_position = current_valve_position
        elif current_position is not None:
            self._attr_current_valve_position = current_position
        if self._attr_current_valve_position is not None:
            self._attr_is_closed = self._attr_current_valve_position == 0
        if is_closed is not None:
            self._attr_is_closed = is_closed
        if is_closing is not None:
            self._attr_is_closing = is_closing
        if is_opening is not None:
            self._attr_is_opening = is_opening
        if reports_position is not None:
            self._attr_reports_position = reports_position

    async def async_open_valve(self) -> None:
        """Open the valve."""
        self._attr_is_closed = False
        self.async_write_ha_state()

    async def async_close_valve(self) -> None:
        """Close valve."""
        self._attr_is_closed = True
        self.async_write_ha_state()

    async def async_set_valve_position(self, position: int) -> None:
        """Move the valve to a specific position."""
        self._attr_current_valve_position = position
        self._attr_is_closed = self._attr_current_valve_position == 0
        self.async_write_ha_state()

    async def async_stop_valve(self) -> None:
        """Stop the valve."""
        self._attr_is_closing = False
        self._attr_is_opening = False
        self.async_write_ha_state()
