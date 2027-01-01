"""Test Synthetic Home valve."""

import pytest


from homeassistant.const import Platform
from homeassistant.components.valve import (
    DOMAIN as VALVE_DOMAIN,
    SERVICE_OPEN_VALVE,
    SERVICE_CLOSE_VALVE,
    SERVICE_SET_VALVE_POSITION,
    SERVICE_STOP_VALVE,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.VALVE]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/valve-example.yaml", "valve.back_yard_water_valve")],
)
async def test_water_valve(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test water valve."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closed"
    assert state.attributes == {
        "friendly_name": "Back Yard Water Valve",
        "supported_features": 7,
        "current_position": 0,
        "is_closed": True,
    }

    await hass.services.async_call(
        VALVE_DOMAIN,
        SERVICE_OPEN_VALVE,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "open"
    assert state.attributes == {
        "friendly_name": "Back Yard Water Valve",
        "supported_features": 7,
        "current_position": 100,
        "is_closed": False,
    }

    await hass.services.async_call(
        VALVE_DOMAIN,
        SERVICE_CLOSE_VALVE,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closed"
    assert state.attributes == {
        "friendly_name": "Back Yard Water Valve",
        "supported_features": 7,
        "current_position": 0,
        "is_closed": True,
    }

    await hass.services.async_call(
        VALVE_DOMAIN,
        SERVICE_SET_VALVE_POSITION,
        service_data={
            ATTR_ENTITY_ID: test_entity,
            "position": 50,
        },
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "open"
    assert state.attributes == {
        "friendly_name": "Back Yard Water Valve",
        "supported_features": 7,
        "current_position": 50,
        "is_closed": False,
    }


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Opening Valve
    id: valve.opening_valve
    state: open
    attributes:
      supported_features:
        - valve.ValveEntityFeature.OPEN
        - valve.ValveEntityFeature.CLOSE
        - valve.ValveEntityFeature.STOP
      is_opening: true
  - name: Idle Valve
    id: valve.idle_valve
    state: open
    attributes:
      is_opening: false
"""
    ],
)
async def test_valve_is_opening(hass: HomeAssistant, setup_integration: None) -> None:
    """Test valve is_opening attribute initialization."""
    opening_state = hass.states.get("valve.opening_valve")
    assert opening_state
    assert opening_state.state == "opening"

    idle_state = hass.states.get("valve.idle_valve")
    assert idle_state
    assert idle_state.state == "open"

    await hass.services.async_call(
        VALVE_DOMAIN,
        SERVICE_STOP_VALVE,
        service_data={ATTR_ENTITY_ID: "valve.opening_valve"},
        blocking=True,
    )
    await hass.async_block_till_done()
    stopped_state = hass.states.get("valve.opening_valve")
    assert stopped_state
    assert stopped_state.state == "open"
