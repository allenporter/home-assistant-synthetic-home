"""Scene platform for Synthetic Home."""

import logging
from typing import Any

from homeassistant.components.scene import DOMAIN as SCENE_DOMAIN, Scene
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedHome

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up scene platform."""
    synthetic_home: ParsedHome = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeScene(entity)
        for entity in synthetic_home.entities
        if entity.platform == SCENE_DOMAIN
    )


class SyntheticHomeScene(SyntheticEntity, Scene):
    """synthetic_home scene class."""

    async def async_activate(self, **kwargs: Any) -> None:
        """Activate the scene."""
        _LOGGER.debug("Activated scene %s", self.entity_id)
