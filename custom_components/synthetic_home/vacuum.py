"""Vacuum platform for Synthetic Home."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.components.vacuum import (
    Segment,
    StateVacuumEntity,
    VacuumEntityFeature,
    VacuumActivity,
    DOMAIN as VACUUM_DOMAIN,
)

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from synthetic_home.common import StateValue

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "supported_features",
    "fan_speed",
    "fan_speed_list",
    "segments",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up vacuum platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticVacuum(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == VACUUM_DOMAIN
    )


class SyntheticVacuum(SyntheticEntity, StateVacuumEntity):
    """synthetic_home vacuum class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        supported_features: VacuumEntityFeature | None = None,
        fan_speed: str | None = None,
        fan_speed_list: list[str] | None = None,
        segments: list[dict[str, Any]] | None = None,
    ) -> None:
        """Initialize the SyntheticVacuum."""
        super().__init__(entity)
        if supported_features is not None:
            self._attr_supported_features = VacuumEntityFeature(0) | supported_features
        if state is not None and state not in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            self._attr_activity = VacuumActivity(state)
        if fan_speed is not None:
            self._attr_fan_speed = fan_speed
        if fan_speed_list is not None:
            self._attr_fan_speed_list = fan_speed_list
        self._segments = [Segment(**segment) for segment in segments or []]

    async def async_stop(self, **kwargs: Any) -> None:
        """Stop the vacuum cleaner.

        This method must be run in the event loop.
        """
        self._attr_activity = VacuumActivity.IDLE
        self.async_write_ha_state()

    async def async_return_to_base(self, **kwargs: Any) -> None:
        """Set the vacuum cleaner to return to the dock.

        This method must be run in the event loop.
        """
        self._attr_activity = VacuumActivity.RETURNING
        self.async_write_ha_state()

    async def async_clean_spot(self, **kwargs: Any) -> None:
        """Perform a spot clean-up."""
        self._attr_activity = VacuumActivity.CLEANING
        self.async_write_ha_state()

    async def async_get_segments(self) -> list[Segment]:
        """Return the cleanable segments configured for this vacuum."""
        return list(self._segments)

    async def async_clean_segments(self, segment_ids: list[str], **kwargs: Any) -> None:
        """Clean the specified segments."""
        self._attr_activity = VacuumActivity.CLEANING
        self.async_write_ha_state()

    async def async_start(self) -> None:
        """Start or resume the cleaning task.

        This method must be run in the event loop.
        """
        self._attr_activity = VacuumActivity.CLEANING
        self.async_write_ha_state()

    async def async_pause(self) -> None:
        """Pause the cleaning task.

        This method must be run in the event loop.
        """
        self._attr_activity = VacuumActivity.PAUSED
        self.async_write_ha_state()

    async def async_set_fan_speed(self, fan_speed: str, **kwargs: Any) -> None:
        """Set fan speed."""
        self._attr_fan_speed = fan_speed
        self.async_write_ha_state()

    async def async_send_command(
        self,
        command: str,
        params: dict[str, Any] | list[Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Send a command to a vacuum cleaner."""
        pass

    async def async_locate(self, **kwargs: Any) -> None:
        """Locate the vacuum cleaner."""
        pass
