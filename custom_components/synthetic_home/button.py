"""Button platform for Synthetic Home."""

import logging

from homeassistant.components.button import (
    DOMAIN as BUTTON_DOMAIN,
    ButtonDeviceClass,
    ButtonEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = {"device_class"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up button platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticHomeButton(
            entity,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == BUTTON_DOMAIN
    )


class SyntheticHomeButton(SyntheticEntity, ButtonEntity):
    """synthetic_home button class."""

    def __init__(
        self,
        entity: ParsedEntity,
        *,
        device_class: ButtonDeviceClass | None = None,
    ) -> None:
        """Initialize SyntheticHomeButton."""
        super().__init__(entity)
        if device_class is not None:
            self._attr_device_class = device_class

    async def async_press(self) -> None:
        """Press the button."""
        _LOGGER.debug("Pressed button %s", self.entity_id)
