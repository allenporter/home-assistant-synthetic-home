"""Test Synthetic Home time."""

from typing import Any

import pytest

from homeassistant.components.time import (
    ATTR_TIME,
    DOMAIN as TIME_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant

from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.time import SyntheticHomeTime


def _dummy_entity() -> ParsedEntity:
    return ParsedEntity(
        platform="time",
        entity_id="time.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up time platform."""
    return [Platform.TIME]


@pytest.mark.parametrize(
    "config_yaml",
    ["entities: [{name: Wake Up, id: time.wake_up}]"],
)
async def test_time_defaults_and_set_value(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test default unknown state and set_value service."""
    state = hass.states.get("time.wake_up")
    assert state
    assert state.state == "unknown"
    assert state.attributes == {"friendly_name": "Wake Up"}

    await hass.services.async_call(
        TIME_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={ATTR_ENTITY_ID: "time.wake_up", ATTR_TIME: "07:15:30"},
        blocking=True,
    )
    state = hass.states.get("time.wake_up")
    assert state
    assert state.state == "07:15:30"


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        pytest.param(
            'entities: [{name: Alarm, id: time.alarm, state: "08:30:00"}]',
            "08:30:00",
            id="state_hms",
        ),
        pytest.param(
            "entities: [{name: Alarm, id: time.alarm, state: 08:30}]",
            "08:30:00",
            # Leading zero avoids PyYAML 1.1 sexagesimal parsing; quote times >= 10:00.
            id="state_unquoted_leading_zero_hm",
        ),
        pytest.param(
            'entities: [{name: Alarm, id: time.alarm, state: "08:30:15.123456"}]',
            "08:30:15.123456",
            id="state_microseconds",
        ),
        pytest.param(
            "entities: [{name: Alarm, id: time.alarm, state: unknown}]",
            "unknown",
            id="state_unknown",
        ),
        pytest.param(
            "entities: [{name: Alarm, id: time.alarm, state: unavailable}]",
            "unknown",
            id="state_unavailable",
        ),
        pytest.param(
            'entities: [{name: Alarm, id: time.alarm, attributes: {native_value: "09:45:00"}}]',
            "09:45:00",
            id="native_value_time",
        ),
        pytest.param(
            'entities: [{name: Alarm, id: time.alarm, state: "08:00:00", attributes: {native_value: "21:30:00"}}]',
            "21:30:00",
            id="native_value_overrides_state",
        ),
        pytest.param(
            'entities: [{name: Alarm, id: time.alarm, state: "08:00:00", attributes: {native_value: unknown}}]',
            "unknown",
            id="unknown_native_value_overrides_state",
        ),
    ],
)
async def test_time_initial_value(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test initial value resolution from state and native_value."""
    state = hass.states.get("time.alarm")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize(
    ("kwargs", "exc_type"),
    [
        pytest.param({"state": 45000}, TypeError, id="state_int"),
        pytest.param({"native_value": True}, TypeError, id="native_value_bool"),
        pytest.param({"state": "invalid"}, ValueError, id="state_invalid"),
        pytest.param({"state": ""}, ValueError, id="state_empty"),
        pytest.param({"native_value": "25:00:00"}, ValueError, id="invalid_hour"),
        pytest.param({"state": "08:30:00Z"}, ValueError, id="state_utc_rejected"),
        pytest.param(
            {"native_value": "08:30:00+02:00"},
            ValueError,
            id="native_value_offset_rejected",
        ),
    ],
)
def test_time_invalid_values(kwargs: dict[str, Any], exc_type: type[Exception]) -> None:
    """Test invalid time types and strings raise TypeError or ValueError."""
    with pytest.raises(exc_type):
        SyntheticHomeTime(_dummy_entity(), **kwargs)


def test_time_platform_registered() -> None:
    """Test that the time platform is loaded by the integration."""
    assert Platform.TIME in PLATFORMS
