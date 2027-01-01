"""Test Synthetic Home datetime."""

from collections.abc import Generator
import datetime as dt
from typing import Any
from unittest.mock import patch

import pytest

from homeassistant.components.datetime import (
    ATTR_DATETIME,
    DOMAIN as DATETIME_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.datetime import SyntheticHomeDateTime
from custom_components.synthetic_home.model import ParsedEntity


def _dummy_entity() -> ParsedEntity:
    return ParsedEntity(
        platform="datetime",
        entity_id="datetime.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up datetime platform."""
    return [Platform.DATETIME]


@pytest.fixture(name="eastern_timezone")
def mock_eastern_timezone() -> Generator[None]:
    """Temporarily set the default time zone to America/New_York."""
    original = dt_util.get_default_time_zone()
    new_tz = dt_util.get_time_zone("America/New_York")
    assert new_tz is not None
    dt_util.set_default_time_zone(new_tz)
    try:
        yield
    finally:
        dt_util.set_default_time_zone(original)


@pytest.mark.parametrize(
    "config_yaml",
    ["entities: [{name: Appointment, id: datetime.appointment}]"],
)
async def test_datetime_defaults_and_set_value(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test default unknown state and set_value service."""
    state = hass.states.get("datetime.appointment")
    assert state
    assert state.state == "unknown"
    assert state.attributes == {"friendly_name": "Appointment"}

    await hass.services.async_call(
        DATETIME_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={
            ATTR_ENTITY_ID: "datetime.appointment",
            ATTR_DATETIME: "2025-06-15T14:30:00+02:00",
        },
        blocking=True,
    )
    state = hass.states.get("datetime.appointment")
    assert state
    assert state.state == "2025-06-15T12:30:00+00:00"


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        pytest.param(
            "entities: [{name: Event, id: datetime.event, state: 2024-01-15T12:30:00Z}]",
            "2024-01-15T12:30:00+00:00",
            id="state_unquoted_utc",
        ),
        pytest.param(
            'entities: [{name: Event, id: datetime.event, state: "2024-01-15T14:30:00+02:00"}]',
            "2024-01-15T12:30:00+00:00",
            id="state_offset_normalized_to_utc",
        ),
        pytest.param(
            "entities: [{name: Event, id: datetime.event, state: unknown}]",
            "unknown",
            id="state_unknown",
        ),
        pytest.param(
            "entities: [{name: Event, id: datetime.event, state: unavailable}]",
            "unknown",
            id="state_unavailable",
        ),
        pytest.param(
            "entities: [{name: Event, id: datetime.event, attributes: {native_value: 2024-03-10T08:00:00Z}}]",
            "2024-03-10T08:00:00+00:00",
            id="native_value_datetime",
        ),
        pytest.param(
            "entities: [{name: Event, id: datetime.event, state: 2024-01-01T00:00:00Z, attributes: {native_value: 2024-12-31T23:59:59Z}}]",
            "2024-12-31T23:59:59+00:00",
            id="native_value_overrides_state",
        ),
        pytest.param(
            "entities: [{name: Event, id: datetime.event, state: 2024-01-01T00:00:00Z, attributes: {native_value: unknown}}]",
            "unknown",
            id="unknown_native_value_overrides_state",
        ),
    ],
)
async def test_datetime_initial_value(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test initial value resolution from state and native_value."""
    state = hass.states.get("datetime.event")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        pytest.param(
            'entities: [{name: Event, id: datetime.event, state: "2024-01-15T12:30:00"}]',
            "2024-01-15T17:30:00+00:00",
            id="naive_datetime",
        ),
        pytest.param(
            "entities: [{name: Event, id: datetime.event, state: 2024-01-15}]",
            "2024-01-15T05:00:00+00:00",
            id="date_only_midnight",
        ),
    ],
)
async def test_datetime_naive_uses_configured_timezone(
    hass: HomeAssistant,
    eastern_timezone: None,
    setup_integration: None,
    expected_state: str,
) -> None:
    """Test naive and date-only strings are interpreted in the default time zone."""
    state = hass.states.get("datetime.event")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize(
    ("kwargs", "exc_type"),
    [
        pytest.param({"state": 1705321800}, TypeError, id="state_int"),
        pytest.param({"native_value": False}, TypeError, id="native_value_bool"),
        pytest.param({"state": "invalid"}, ValueError, id="state_invalid"),
        pytest.param({"state": ""}, ValueError, id="state_empty"),
        pytest.param(
            {"native_value": "2024-01-15T25:00:00Z"},
            ValueError,
            id="native_value_invalid_hour",
        ),
    ],
)
def test_datetime_invalid_values(
    kwargs: dict[str, Any], exc_type: type[Exception]
) -> None:
    """Test invalid datetime types and strings raise TypeError or ValueError."""
    with pytest.raises(exc_type):
        SyntheticHomeDateTime(_dummy_entity(), **kwargs)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(
            dt.datetime(2025, 1, 15, 14, 30, tzinfo=dt.timezone(dt.timedelta(hours=2))),
            dt.datetime(2025, 1, 15, 12, 30, tzinfo=dt.UTC),
            id="offset_to_utc",
        ),
        pytest.param(
            dt.datetime(2025, 1, 15, 12, 30),
            dt.datetime(2025, 1, 15, 17, 30, tzinfo=dt.UTC),
            id="naive_uses_default_tz",
        ),
    ],
)
async def test_datetime_async_set_value_normalizes_to_utc(
    eastern_timezone: None,
    value: dt.datetime,
    expected: dt.datetime,
) -> None:
    """Test direct async_set_value calls normalize native_value to UTC."""
    entity = SyntheticHomeDateTime(_dummy_entity())
    with patch.object(entity, "async_write_ha_state"):
        await entity.async_set_value(value)
    assert entity.native_value == expected
    assert entity.native_value is not None
    assert entity.native_value.tzinfo == dt.UTC


def test_datetime_platform_registered() -> None:
    """Test that the datetime platform is loaded by the integration."""
    assert Platform.DATETIME in PLATFORMS
