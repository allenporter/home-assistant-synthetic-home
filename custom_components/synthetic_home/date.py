"""Date platform for Synthetic Home."""

import datetime as dt

from homeassistant.components.date import DOMAIN as DATE_DOMAIN, DateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from synthetic_home.common import StateValue

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {"native_value"}


def _parse_date(name: str, value: StateValue) -> dt.date:
    """Parse an ISO 8601 date string."""
    if not isinstance(value, str):
        raise TypeError(f"Expected string value for '{name}', got '{value}'")
    return dt.date.fromisoformat(value)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up date platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeDate(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == DATE_DOMAIN
    )


class SyntheticHomeDate(SyntheticEntity, DateEntity):
    """synthetic_home date class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        native_value: StateValue | None = None,
    ) -> None:
        """Initialize SyntheticHomeDate."""
        super().__init__(entity)
        self._attr_native_value: dt.date | None = None
        raw_value = native_value if native_value is not None else state
        if raw_value is not None and raw_value not in (
            STATE_UNKNOWN,
            STATE_UNAVAILABLE,
        ):
            self._attr_native_value = _parse_date(
                "native_value" if native_value is not None else "state",
                raw_value,
            )

    async def async_set_value(self, value: dt.date) -> None:
        """Update the current date."""
        self._attr_native_value = value
        self.async_write_ha_state()
