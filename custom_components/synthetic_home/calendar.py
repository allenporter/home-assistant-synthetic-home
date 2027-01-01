"""Calendar platform for Synthetic Home."""

import datetime as dt
import logging
from typing import Any
import uuid

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.components.calendar import (
    CalendarEntity,
    CalendarEntityFeature,
    CalendarEvent,
    DOMAIN as CALENDAR_DOMAIN,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = set(
    {
        "supported_features",
        "events",
    }
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up calendar platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticCalendarEntity(
            entity, **filter_attributes(entity, SUPPORTED_ATTRIBUTES)
        )
        for entity in synthetic_home.entities
        if entity.platform == CALENDAR_DOMAIN
    )


def parse_date_or_datetime(value: str) -> dt.date | dt.datetime:
    """Parse a date or datetime value from an isoformat string."""
    if len(value) > 10 or "T" in value:
        return dt.datetime.fromisoformat(value)
    return dt.date.fromisoformat(value)


DATETIME_FIELDS = {
    "start": "start",
    "end": "end",
    "dtstart": "start",
    "dtend": "end",
}


def create_event(attributes: dict[str, Any]) -> CalendarEvent:
    """Create a calendar event from the specified attributes."""
    fields: dict[str, Any] = {}
    for attribute in ("summary", "description", "location", "uid"):
        if value := attributes.get(attribute):
            fields[attribute] = value
    if "uid" not in fields:
        fields["uid"] = str(uuid.uuid4())
    for from_field, to_field in DATETIME_FIELDS.items():
        if value := attributes.get(from_field):
            if isinstance(value, dt.datetime) or isinstance(value, dt.date):
                fields[to_field] = value
            else:
                fields[to_field] = parse_date_or_datetime(value)
    _LOGGER.debug("create_event1=%s", attributes)
    _LOGGER.debug("create_event2=%s", fields)
    return CalendarEvent(**fields)


class SyntheticCalendarEntity(SyntheticEntity, CalendarEntity):
    """synthetic_home calendar class."""

    def __init__(
        self,
        entity: ParsedEntity,
        *,
        supported_features: CalendarEntityFeature | None = None,
        events: list[dict[str, Any]] | None = None,
    ) -> None:
        """Initialize the SyntheticCalendarEntity."""
        super().__init__(entity)
        if supported_features is not None:
            self._attr_supported_features = (
                CalendarEntityFeature(0) | supported_features
            )
        self._events = [create_event(event) for event in events or []]

    @property
    def event(self) -> CalendarEvent | None:
        """Get the next active or upcoming calendar event."""
        now = dt_util.now()
        # Use strict > to match HA's half-open [start, end) window and end alarm.
        return min(
            (event for event in self._events if event.end_datetime_local > now),
            key=lambda event: event.start_datetime_local,
            default=None,
        )

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: dt.datetime,
        end_date: dt.datetime,
    ) -> list[CalendarEvent]:
        """Return calendar events within a datetime range."""
        result = []
        for event in self._events:
            if event.end_datetime_local < start_date:
                continue
            if end_date < event.start_datetime_local:
                continue
            result.append(event)
        return result

    def _find_event_index(self, uid: str) -> int:
        """Return the index of the event with the given uid."""
        for index, event in enumerate(self._events):
            if event.uid == uid:
                return index
        raise HomeAssistantError(f"Event with uid '{uid}' not found")

    async def async_create_event(self, **kwargs: Any) -> None:
        """Add a new event to calendar."""
        self._events.append(create_event(kwargs))
        self.async_write_ha_state()

    async def async_update_event(
        self,
        uid: str,
        event: dict[str, Any],
        recurrence_id: str | None = None,
        recurrence_range: str | None = None,
    ) -> None:
        """Update an existing event on the calendar."""
        index = self._find_event_index(uid)
        self._events[index] = create_event({**event, "uid": uid})
        self.async_write_ha_state()

    async def async_delete_event(
        self,
        uid: str,
        recurrence_id: str | None = None,
        recurrence_range: str | None = None,
    ) -> None:
        """Delete an event on the calendar."""
        index = self._find_event_index(uid)
        del self._events[index]
        self.async_write_ha_state()
