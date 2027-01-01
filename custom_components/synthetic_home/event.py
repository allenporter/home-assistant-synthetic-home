"""Event platform for Synthetic Home."""

from typing import Any

from homeassistant.components.event import (
    DOMAIN as EVENT_DOMAIN,
    EventDeviceClass,
    EventEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, ParsedHome, filter_attributes

SUPPORTED_ATTRIBUTES = {"device_class", "event_types", "event_type"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up event platform."""
    synthetic_home: ParsedHome = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeEventEntity(
            entity, **filter_attributes(entity, SUPPORTED_ATTRIBUTES)
        )
        for entity in synthetic_home.entities
        if entity.platform == EVENT_DOMAIN
    )


class SyntheticHomeEventEntity(SyntheticEntity, EventEntity):
    """synthetic_home event entity class."""

    def __init__(
        self,
        entity: ParsedEntity,
        *,
        device_class: EventDeviceClass | None = None,
        event_types: list[str] | None = None,
        event_type: str | None = None,
    ) -> None:
        """Initialize SyntheticHomeEventEntity."""
        super().__init__(entity)
        if device_class is not None:
            self._attr_device_class = device_class
        if event_types is not None and not isinstance(event_types, list):
            raise TypeError(
                f"Expected type 'list' for 'event_types', got: '{event_types}'"
            )
        # EventEntity.event_types raises AttributeError when unset during state writes.
        self._attr_event_types = list(event_types) if event_types is not None else []
        self._initial_event_type = event_type
        if event_type is not None:
            self._trigger_event(event_type)

    async def async_added_to_hass(self) -> None:
        """Seed the initial event if restore state had no prior event."""
        await super().async_added_to_hass()
        # RestoreEntity resets __init__ state to None when restoring "unknown".
        if self.state is None and self._initial_event_type is not None:
            self._trigger_event(self._initial_event_type)

    @callback
    def trigger_event(
        self, event_type: str, event_attributes: dict[str, Any] | None = None
    ) -> None:
        """Trigger a synthetic event and write the updated state."""
        self._trigger_event(event_type, event_attributes)
        self.async_write_ha_state()
