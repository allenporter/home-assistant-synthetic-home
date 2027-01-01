"""Binary sensor platform for Synthetic Home."""

import logging


from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorDeviceClass,
    DOMAIN as BINARY_SENSOR_DOMAIN,
)
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.core import HomeAssistant
from synthetic_home.common import StateValue

from . import SyntheticHomeConfigEntry
from .model import ParsedEntity, filter_attributes
from .entity import SyntheticEntity

_LOGGER = logging.getLogger(__name__)


SUPPORTED_ATTRIBUTES = {"device_class"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary_sensor platform."""

    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticHomeBinarySensor(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == BINARY_SENSOR_DOMAIN
    )


class SyntheticHomeBinarySensor(SyntheticEntity, BinarySensorEntity):
    """synthetic_home binary_sensor class."""

    def __init__(
        self,
        entity: ParsedEntity,
        *,
        device_class: BinarySensorDeviceClass | None = None,
        state: StateValue | None = None,
    ) -> None:
        """Initialize SyntheticHomeBinarySensor."""
        super().__init__(entity)
        if device_class is not None:
            self._attr_device_class = device_class
        if state is not None:
            if isinstance(state, str):
                self._attr_is_on = state == "True" or state == "on"
            else:
                self._attr_is_on = bool(state)
        else:
            self._attr_is_on = False
