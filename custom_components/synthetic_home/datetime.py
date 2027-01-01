"""Date/time platform for Synthetic Home."""

import datetime as dt

from homeassistant.components.datetime import (
    DOMAIN as DATETIME_DOMAIN,
    DateTimeEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util
from synthetic_home.common import StateValue

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {"native_value"}


def _parse_datetime(name: str, value: StateValue) -> dt.datetime:
    """Parse an ISO 8601 datetime string and normalize it to UTC."""
    if not isinstance(value, str):
        raise TypeError(f"Expected string value for '{name}', got '{value}'")
    # DateTimeEntity.state requires tzinfo; as_utc applies the default time zone to naive values.
    return dt_util.as_utc(dt.datetime.fromisoformat(value))


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up datetime platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeDateTime(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == DATETIME_DOMAIN
    )


class SyntheticHomeDateTime(SyntheticEntity, DateTimeEntity):
    """synthetic_home datetime class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        native_value: StateValue | None = None,
    ) -> None:
        """Initialize SyntheticHomeDateTime."""
        super().__init__(entity)
        self._attr_native_value: dt.datetime | None = None
        raw_value = native_value if native_value is not None else state
        if raw_value is not None and raw_value not in (
            STATE_UNKNOWN,
            STATE_UNAVAILABLE,
        ):
            self._attr_native_value = _parse_datetime(
                "native_value" if native_value is not None else "state",
                raw_value,
            )

    async def async_set_value(self, value: dt.datetime) -> None:
        """Update the current date and time."""
        self._attr_native_value = dt_util.as_utc(value)
        self.async_write_ha_state()
