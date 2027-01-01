"""Test Synthetic Home date."""

from typing import Any

import pytest

from homeassistant.components.date import (
    ATTR_DATE,
    DOMAIN as DATE_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant

from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.date import SyntheticHomeDate
from custom_components.synthetic_home.model import ParsedEntity


def _dummy_entity() -> ParsedEntity:
    return ParsedEntity(
        platform="date",
        entity_id="date.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up date platform."""
    return [Platform.DATE]


@pytest.mark.parametrize(
    "config_yaml",
    ["entities: [{name: Birthday, id: date.birthday}]"],
)
async def test_date_defaults_and_set_value(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test default unknown state and set_value service."""
    state = hass.states.get("date.birthday")
    assert state
    assert state.state == "unknown"
    assert state.attributes == {"friendly_name": "Birthday"}

    await hass.services.async_call(
        DATE_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={ATTR_ENTITY_ID: "date.birthday", ATTR_DATE: "2025-06-15"},
        blocking=True,
    )
    state = hass.states.get("date.birthday")
    assert state
    assert state.state == "2025-06-15"


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        pytest.param(
            "entities: [{name: Target, id: date.target, state: 2024-01-15}]",
            "2024-01-15",
            id="state_unquoted_date",
        ),
        pytest.param(
            'entities: [{name: Target, id: date.target, state: "2024-02-29"}]',
            "2024-02-29",
            id="state_quoted_leap_date",
        ),
        pytest.param(
            "entities: [{name: Target, id: date.target, state: unknown}]",
            "unknown",
            id="state_unknown",
        ),
        pytest.param(
            "entities: [{name: Target, id: date.target, state: unavailable}]",
            "unknown",
            id="state_unavailable",
        ),
        pytest.param(
            "entities: [{name: Target, id: date.target, attributes: {native_value: 2024-03-10}}]",
            "2024-03-10",
            id="native_value_date",
        ),
        pytest.param(
            "entities: [{name: Target, id: date.target, state: 2024-01-01, attributes: {native_value: 2024-12-31}}]",
            "2024-12-31",
            id="native_value_overrides_state",
        ),
        pytest.param(
            "entities: [{name: Target, id: date.target, state: 2024-01-01, attributes: {native_value: unknown}}]",
            "unknown",
            id="unknown_native_value_overrides_state",
        ),
    ],
)
async def test_date_initial_value(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test initial value resolution from state and native_value."""
    state = hass.states.get("date.target")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize(
    ("kwargs", "exc_type"),
    [
        pytest.param({"state": 20240115}, TypeError, id="state_int"),
        pytest.param({"native_value": True}, TypeError, id="native_value_bool"),
        pytest.param({"state": "invalid"}, ValueError, id="state_invalid"),
        pytest.param({"state": ""}, ValueError, id="state_empty"),
        pytest.param(
            {"state": "2024-01-15T12:00:00"},
            ValueError,
            id="state_datetime_rejected",
        ),
        pytest.param(
            {"native_value": "2023-02-29"},
            ValueError,
            id="native_value_invalid_calendar_date",
        ),
    ],
)
def test_date_invalid_values(kwargs: dict[str, Any], exc_type: type[Exception]) -> None:
    """Test invalid date types and strings raise TypeError or ValueError."""
    with pytest.raises(exc_type):
        SyntheticHomeDate(_dummy_entity(), **kwargs)


def test_date_platform_registered() -> None:
    """Test that the date platform is loaded by the integration."""
    assert Platform.DATE in PLATFORMS
