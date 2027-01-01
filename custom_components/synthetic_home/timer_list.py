"""Timer list platform for Synthetic Home."""

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.timer_list import (
    DOMAIN as TIMER_LIST_DOMAIN,
    InMemoryTimerListEntity,
    TimerItem,
    TimerListEntityFeature,
    TimerStatus,
)
from homeassistant.components.timer_list.in_memory import MAX_ARCHIVED_TIMERS
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util, ulid as ulid_util

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, ParsedHome, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "supported_features",
    "timers",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up timer_list platform."""
    synthetic_home: ParsedHome = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeTimerList(
            entity, **filter_attributes(entity, SUPPORTED_ATTRIBUTES)
        )
        for entity in synthetic_home.entities
        if entity.platform == TIMER_LIST_DOMAIN
    )


def _parse_utc_datetime(value: datetime | str) -> datetime:
    """Parse a datetime or ISO string and convert it to UTC."""
    return dt_util.as_utc(cv.datetime(value))


def create_timer_item(attributes: dict[str, Any], now: datetime) -> TimerItem:
    """Create a TimerItem from synthetic YAML attributes.

    Requires ``duration`` or ``created_duration`` (``created_duration`` takes
    precedence when not ``None``). ``status`` defaults to ``active``, and
    ``timer_id`` defaults to a generated ULID when omitted or empty. Only
    fields matching the item's status are populated (``finishes_at`` for
    active, ``paused_remaining`` for paused, ``ended_at`` for finished or
    cancelled); cross-status fields are ignored. Raises ``TypeError``,
    ``ValueError``, or ``probatio.Invalid`` for invalid values.
    """
    if not isinstance(attributes, dict):
        raise TypeError(f"Expected type 'dict' for timer item, got: '{attributes}'")

    raw_duration = attributes.get("created_duration")
    if raw_duration is None:
        raw_duration = attributes.get("duration")
    if raw_duration is None:
        raise ValueError("Timer item requires 'duration' or 'created_duration'")
    created_duration = cv.positive_time_period(raw_duration)

    raw_total = attributes.get("total_duration")
    total_duration = (
        cv.positive_time_period(raw_total) if raw_total is not None else timedelta(0)
    )
    raw_created_at = attributes.get("created_at")
    created_at = (
        _parse_utc_datetime(raw_created_at) if raw_created_at is not None else now
    )
    status = TimerStatus(attributes.get("status", TimerStatus.ACTIVE))

    raw_timer_id = attributes.get("timer_id")
    if raw_timer_id is not None and not isinstance(raw_timer_id, str):
        raise TypeError(f"Expected type 'str' for 'timer_id', got: '{raw_timer_id}'")
    timer_id = raw_timer_id or ulid_util.ulid_now()

    name = attributes.get("name")
    if name is not None and not isinstance(name, str):
        raise TypeError(f"Expected type 'str' for 'name', got: '{name}'")

    finishes_at: datetime | None = None
    paused_remaining: timedelta | None = None
    ended_at: datetime | None = None
    if status == TimerStatus.ACTIVE:
        raw_finishes_at = attributes.get("finishes_at")
        finishes_at = (
            _parse_utc_datetime(raw_finishes_at)
            if raw_finishes_at is not None
            else created_at + created_duration
        )
    elif status == TimerStatus.PAUSED:
        raw_paused_remaining = attributes.get("paused_remaining")
        paused_remaining = (
            cv.positive_time_period(raw_paused_remaining)
            if raw_paused_remaining is not None
            else created_duration
        )
    else:
        raw_ended_at = attributes.get("ended_at")
        ended_at = (
            _parse_utc_datetime(raw_ended_at) if raw_ended_at is not None else now
        )

    return TimerItem(
        timer_id=timer_id,
        name=name,
        status=status,
        created_duration=created_duration,
        created_at=created_at,
        total_duration=total_duration,
        finishes_at=finishes_at,
        paused_remaining=paused_remaining,
        ended_at=ended_at,
    )


class SyntheticHomeTimerList(SyntheticEntity, InMemoryTimerListEntity):
    """synthetic_home timer_list entity class."""

    def __init__(
        self,
        entity: ParsedEntity,
        *,
        supported_features: TimerListEntityFeature | None = None,
        timers: list[dict[str, Any]] | None = None,
    ) -> None:
        """Initialize SyntheticHomeTimerList."""
        # SyntheticEntity.__init__ does not call super().__init__(), so initialize
        # InMemoryTimerListEntity explicitly to set up timer storage and listeners.
        SyntheticEntity.__init__(self, entity)
        InMemoryTimerListEntity.__init__(self)
        if supported_features is not None:
            self._attr_supported_features = (
                TimerListEntityFeature(0) | supported_features
            )
        if timers is not None:
            if not isinstance(timers, list):
                raise TypeError(f"Expected type 'list' for 'timers', got: '{timers}'")
            now = dt_util.utcnow()
            for raw_timer in timers:
                item = create_timer_item(raw_timer, now)
                if item.timer_id in self._timers:
                    raise ValueError(f"Duplicate timer_id '{item.timer_id}'")
                self._timers[item.timer_id] = item
            # Trim directly without _evict_archived(), which writes HA state before self.hass is set.
            archived = sorted(
                (timer.ended_at, timer.timer_id)
                for timer in self._timers.values()
                if timer.ended_at is not None
            )
            for _, timer_id in archived[: max(0, len(archived) - MAX_ARCHIVED_TIMERS)]:
                del self._timers[timer_id]

    async def async_added_to_hass(self) -> None:
        """Schedule initial active timers once attached to Home Assistant."""
        await super().async_added_to_hass()
        # _schedule registers callbacks via self.hass, which is unset in __init__.
        for timer in list(self._timers.values()):
            if timer.status == TimerStatus.ACTIVE and timer.finishes_at is not None:
                self._schedule(timer, timer.finishes_at)
