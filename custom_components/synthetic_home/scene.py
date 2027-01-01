"""Scene platform for Synthetic Home."""

import logging
from typing import Any

from homeassistant.components.scene import DOMAIN as SCENE_DOMAIN, Scene
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up scene platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticHomeScene(entity)
        for entity in synthetic_home.entities
        if entity.platform == SCENE_DOMAIN
    )


class SyntheticHomeScene(SyntheticEntity, Scene):
    """synthetic_home scene class."""

    async def async_activate(self, **kwargs: Any) -> None:
        """Activate the scene."""
        _LOGGER.debug("Activated scene %s", self.entity_id)
