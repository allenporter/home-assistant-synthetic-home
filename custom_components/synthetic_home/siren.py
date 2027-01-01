"""Siren platform for Synthetic Home."""

from typing import Any

from homeassistant.components.siren import (
    DOMAIN as SIREN_DOMAIN,
    SirenEntity,
    SirenEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "available_tones",
    "is_on",
    "supported_features",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up siren platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeSiren(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == SIREN_DOMAIN
    )


class SyntheticHomeSiren(SyntheticEntity, SirenEntity):
    """synthetic_home siren class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: str | None = None,
        *,
        is_on: bool | None = None,
        supported_features: SirenEntityFeature | None = None,
        available_tones: list[int | str] | dict[int, str] | None = None,
    ) -> None:
        """Initialize SyntheticHomeSiren."""
        super().__init__(entity)
        # Always expose TURN_ON/TURN_OFF (matching fan.py) so fixtures that
        # only list optional features like VOLUME_SET remain controllable.
        self._attr_supported_features = (
            SirenEntityFeature.TURN_ON | SirenEntityFeature.TURN_OFF
        )
        if supported_features is not None:
            self._attr_supported_features |= supported_features
        if state is not None:
            # PyYAML + mashumaro coerce unquoted on/true to "True".
            self._attr_is_on = state in ("on", "True")
        if is_on is not None:
            self._attr_is_on = is_on
        if available_tones is not None:
            self._attr_available_tones = available_tones

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the siren."""
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the siren."""
        self._attr_is_on = False
        self.async_write_ha_state()
