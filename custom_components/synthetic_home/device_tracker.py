"""Device tracker platform for Synthetic Home."""

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.components import zone
from homeassistant.components.device_tracker import (
    TrackerEntity,
    DOMAIN as DEVICE_TRACKER_DOMAIN,
)
from homeassistant.const import STATE_HOME, STATE_NOT_HOME
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from synthetic_home.common import StateValue

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = set(
    {
        "location_name",
        "latitude",
        "longitude",
        "location_accuracy",
        "in_zones",
    }
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up device_tracker platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeTrackerEntity(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == DEVICE_TRACKER_DOMAIN
    )


def _location_to_in_zones(location: str) -> list[str] | None:
    """Map a legacy location name or entity state to TrackerEntity in_zones.

    Returns None for blank or incomplete zone values so TrackerEntity can fall
    back to GPS coordinates. Unknown zone names resolve to not_home in Home
    Assistant because TrackerEntity discards nonexistent zones.
    """
    normalized = location.strip()
    if not normalized:
        return None
    lowered = normalized.lower()
    if lowered == STATE_HOME:
        return [zone.ENTITY_ID_HOME]
    if lowered == STATE_NOT_HOME:
        return []
    zone_prefix = f"{zone.DOMAIN}."
    if lowered.startswith(zone_prefix):
        zone_slug = lowered.removeprefix(zone_prefix).strip()
        return [f"{zone_prefix}{zone_slug}"] if zone_slug else None
    return [f"{zone_prefix}{slugify(normalized)}"]


class SyntheticHomeTrackerEntity(SyntheticEntity, TrackerEntity):
    """synthetic_home tracker entity class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        location_name: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        location_accuracy: int | None = None,
        in_zones: list[str] | None = None,
    ) -> None:
        """Initialize SyntheticHomeTrackerEntity."""
        super().__init__(entity)
        # Map legacy state/location_name inputs to in_zones because
        # TrackerEntity._attr_location_name is deprecated and removed in HA 2027.7.
        if in_zones is not None:
            self._attr_in_zones = in_zones
        elif isinstance(
            location := location_name if location_name is not None else state, str
        ):
            self._attr_in_zones = _location_to_in_zones(location)
        if latitude is not None:
            self._attr_latitude = latitude
        if longitude is not None:
            self._attr_longitude = longitude
        if location_accuracy is not None:
            self._attr_location_accuracy = location_accuracy
