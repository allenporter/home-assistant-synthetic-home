"""Text platform for Synthetic Home."""

from homeassistant.components.text import (
    DOMAIN as TEXT_DOMAIN,
    TextEntity,
    TextMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from synthetic_home.common import StateValue

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "native_value",
    "mode",
    "native_min",
    "native_max",
    "pattern",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up text platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeText(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == TEXT_DOMAIN
    )


class SyntheticHomeText(SyntheticEntity, TextEntity):
    """synthetic_home text class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        native_value: StateValue | None = None,
        mode: TextMode | str | None = None,
        native_min: int | None = None,
        native_max: int | None = None,
        pattern: str | None = None,
    ) -> None:
        """Initialize SyntheticHomeText."""
        super().__init__(entity)
        self._attr_native_value = None
        if native_value is not None:
            self._attr_native_value = str(native_value)
        elif state is not None:
            self._attr_native_value = str(state)
        if mode is not None:
            self._attr_mode = TextMode(mode)
        if native_min is not None:
            self._attr_native_min = native_min
        if native_max is not None:
            self._attr_native_max = native_max
        if pattern is not None:
            self._attr_pattern = pattern

    async def async_set_value(self, value: str) -> None:
        """Update the value."""
        self._attr_native_value = value
        self.async_write_ha_state()
