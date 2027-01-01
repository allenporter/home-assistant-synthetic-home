"""Button platform for Synthetic Home."""

import logging

from homeassistant.components.button import (
    DOMAIN as BUTTON_DOMAIN,
    ButtonDeviceClass,
    ButtonEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = {"device_class"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up button platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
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
