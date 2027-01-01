"""Test Synthetic Home cover."""

import datetime as dt

import pytest
from syrupy import SnapshotAssertion

from homeassistant.const import Platform
from homeassistant.components.cover import (
    DOMAIN as COVER_DOMAIN,
    SERVICE_OPEN_COVER,
    SERVICE_CLOSE_COVER,
    SERVICE_SET_COVER_POSITION,
    SERVICE_STOP_COVER,
    ATTR_POSITION,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.COVER]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/smart-blinds-example.yaml", "cover.left_shade")],
)
async def test_smart_blinds(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test smart blinds which are a positionable cover."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closed"
    assert state.attributes == {
        "friendly_name": "Left Shade",
        "device_class": "blind",
        "current_position": 0,
        "supported_features": 7,
        "is_closed": True,
    }

    await hass.services.async_call(
        COVER_DOMAIN,
        SERVICE_SET_COVER_POSITION,
        service_data={ATTR_ENTITY_ID: test_entity, ATTR_POSITION: 54},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "opening"

    for _ in range(7):
        future = dt_util.utcnow() + dt.timedelta(seconds=1)
        async_fire_time_changed(hass, future)
        await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "open"
    assert state.attributes == {
        "friendly_name": "Left Shade",
        "device_class": "blind",
        "current_position": 54,
        "supported_features": 7,
        "is_closed": False,
    }

    await hass.services.async_call(
        COVER_DOMAIN,
        SERVICE_SET_COVER_POSITION,
        service_data={ATTR_ENTITY_ID: test_entity, ATTR_POSITION: 22},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closing"

    for _ in range(5):
        future = dt_util.utcnow() + dt.timedelta(seconds=1)
        async_fire_time_changed(hass, future)
        await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "open"
    assert state.attributes == {
        "friendly_name": "Left Shade",
        "device_class": "blind",
        "current_position": 22,
        "supported_features": 7,
        "is_closed": False,
    }


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/garage-door-example.yaml", "cover.garage_door")],
)
async def test_garage_door(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test a garage door device."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closed"
    assert state.attributes == {
        "friendly_name": "Garage Door",
        "device_class": "garage",
        "current_position": 0,
        "supported_features": 3,
        "is_closed": True,
    }

    await hass.services.async_call(
        COVER_DOMAIN,
        SERVICE_OPEN_COVER,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "opening"

    for _ in range(11):
        future = dt_util.utcnow() + dt.timedelta(seconds=1)
        async_fire_time_changed(hass, future)
        await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "open"
    assert state.attributes == {
        "friendly_name": "Garage Door",
        "device_class": "garage",
        "current_position": 100,
        "supported_features": 3,
        "is_closed": False,
    }

    await hass.services.async_call(
        COVER_DOMAIN,
        SERVICE_CLOSE_COVER,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closing"

    for _ in range(11):
        future = dt_util.utcnow() + dt.timedelta(seconds=1)
        async_fire_time_changed(hass, future)
        await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closed"
    assert state.attributes == {
        "friendly_name": "Garage Door",
        "device_class": "garage",
        "current_position": 0,
        "supported_features": 3,
        "is_closed": True,
    }


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/gate-example.yaml", "cover.driveway_gate")],
)
async def test_gate(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test a gate device as a cover entity."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "closed"
    assert state.attributes == {
        "friendly_name": "Driveway Gate",
        "device_class": "gate",
        "current_position": 0,
        "supported_features": 3,
        "is_closed": True,
    }


@pytest.mark.parametrize(
    ("config_yaml_fixture"),
    [
        (f"{FIXTURES}/smart-blinds-open.yaml"),
        (f"{FIXTURES}/smart-blinds-closed.yaml"),
    ],
)
async def test_smart_blinds_states(
    hass: HomeAssistant,
    setup_integration: None,
    config_entry: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test an HVAC device with restorable state."""

    state = hass.states.get("cover.left_shade")
    assert state
    assert (state.state, state.attributes) == snapshot


STOPPABLE_COVER_YAML = """
---
entities:
  - name: Left Shade
    id: cover.left_shade
    state: closed
    attributes:
      device_class: cover.CoverDeviceClass.BLIND
      supported_features:
        - cover.CoverEntityFeature.OPEN
        - cover.CoverEntityFeature.CLOSE
        - cover.CoverEntityFeature.STOP
        - cover.CoverEntityFeature.SET_POSITION
"""


@pytest.mark.parametrize(("config_yaml"), [STOPPABLE_COVER_YAML])
async def test_stop_cover_while_opening_and_closing(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test stopping a cover mid-movement clears opening/closing state."""
    entity_id = "cover.left_shade"
    target = {ATTR_ENTITY_ID: entity_id}

    # Start opening and advance two steps (position 20)
    await hass.services.async_call(
        COVER_DOMAIN, SERVICE_OPEN_COVER, target, blocking=True
    )
    for _ in range(2):
        async_fire_time_changed(hass, dt_util.utcnow() + dt.timedelta(seconds=1))
        await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state and state.state == "opening"
    assert state.attributes["current_position"] == 20

    # Stop mid-opening; state immediately settles to open at position 20
    await hass.services.async_call(
        COVER_DOMAIN, SERVICE_STOP_COVER, target, blocking=True
    )
    state = hass.states.get(entity_id)
    assert state and state.state == "open"
    assert state.attributes["is_closed"] is False
    assert state.attributes["current_position"] == 20

    async_fire_time_changed(hass, dt_util.utcnow() + dt.timedelta(seconds=1))
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state and state.state == "open"
    assert state.attributes["current_position"] == 20

    # Start closing, advance one step (position 10), then stop
    await hass.services.async_call(
        COVER_DOMAIN, SERVICE_CLOSE_COVER, target, blocking=True
    )
    async_fire_time_changed(hass, dt_util.utcnow() + dt.timedelta(seconds=1))
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state and state.state == "closing"
    assert state.attributes["current_position"] == 10

    await hass.services.async_call(
        COVER_DOMAIN, SERVICE_STOP_COVER, target, blocking=True
    )
    state = hass.states.get(entity_id)
    assert state and state.state == "open"
    assert state.attributes["is_closed"] is False
    assert state.attributes["current_position"] == 10

    async_fire_time_changed(hass, dt_util.utcnow() + dt.timedelta(seconds=1))
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state and state.state == "open"
    assert state.attributes["current_position"] == 10


@pytest.mark.parametrize(("config_yaml"), [STOPPABLE_COVER_YAML])
async def test_stop_cover_at_closed_position(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test stopping a cover while still at position 0 returns to closed."""
    entity_id = "cover.left_shade"
    target = {ATTR_ENTITY_ID: entity_id}

    await hass.services.async_call(
        COVER_DOMAIN, SERVICE_OPEN_COVER, target, blocking=True
    )
    state = hass.states.get(entity_id)
    assert state and state.state == "opening"

    await hass.services.async_call(
        COVER_DOMAIN, SERVICE_STOP_COVER, target, blocking=True
    )
    state = hass.states.get(entity_id)
    assert state and state.state == "closed"
    assert state.attributes["is_closed"] is True
    assert state.attributes["current_position"] == 0
