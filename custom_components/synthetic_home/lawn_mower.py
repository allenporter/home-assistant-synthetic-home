"""Lawn mower platform for Synthetic Home."""

from homeassistant.components.lawn_mower import (
    DOMAIN as LAWN_MOWER_DOMAIN,
    LawnMowerActivity,
    LawnMowerEntity,
    LawnMowerEntityFeature,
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
    "activity",
    "supported_features",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up lawn mower platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeLawnMower(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == LAWN_MOWER_DOMAIN
    )


class SyntheticHomeLawnMower(SyntheticEntity, LawnMowerEntity):
    """synthetic_home lawn mower class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        activity: StateValue | None = None,
        supported_features: LawnMowerEntityFeature | None = None,
    ) -> None:
        """Initialize SyntheticHomeLawnMower."""
        super().__init__(entity)
        if supported_features is not None:
            self._attr_supported_features = (
                LawnMowerEntityFeature(0) | supported_features
            )
        raw_activity = activity if activity is not None else state
        if raw_activity is not None and raw_activity not in (
            STATE_UNKNOWN,
            STATE_UNAVAILABLE,
        ):
            self._attr_activity = LawnMowerActivity(raw_activity)

    async def async_start_mowing(self) -> None:
        """Start or resume mowing."""
        self._attr_activity = LawnMowerActivity.MOWING
        self.async_write_ha_state()

    async def async_pause(self) -> None:
        """Pause the lawn mower."""
        self._attr_activity = LawnMowerActivity.PAUSED
        self.async_write_ha_state()

    async def async_dock(self) -> None:
        """Dock the lawn mower."""
        # Transition directly to docked without a synthetic timer.
        self._attr_activity = LawnMowerActivity.DOCKED
        self.async_write_ha_state()

    async def async_stop(self) -> None:
        """Stop the lawn mower."""
        self._attr_activity = LawnMowerActivity.IDLE
        self.async_write_ha_state()
