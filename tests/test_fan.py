"""Test Synthetic Home fan."""

import pytest
from syrupy import SnapshotAssertion

from homeassistant.const import Platform
from homeassistant.components.fan import (
    ATTR_OSCILLATING,
    ATTR_PERCENTAGE,
    ATTR_PRESET_MODE,
    DOMAIN as FAN_DOMAIN,
    SERVICE_OSCILLATE,
)
from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_ON, SERVICE_TURN_OFF
from homeassistant.core import HomeAssistant

from pytest_homeassistant.common import MockConfigEntry

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.FAN]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/fan-example.yaml", "fan.counter_fan")],
)
async def test_fan(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test fan."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Counter Fan",
        "supported_features": 51,
        "oscillating": False,
        "percentage": 0,
        "percentage_step": 1.0,
        "preset_mode": None,
        "preset_modes": None,
    }

    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"
    assert state.attributes["percentage"] == 100

    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_OSCILLATE,
        service_data={ATTR_ENTITY_ID: test_entity, ATTR_OSCILLATING: True},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"
    assert state.attributes["percentage"] == 100
    assert state.attributes.get("oscillating")

    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_OSCILLATE,
        service_data={ATTR_ENTITY_ID: test_entity, ATTR_OSCILLATING: False},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"
    assert state.attributes["percentage"] == 100
    assert not state.attributes.get("oscillating")

    await hass.services.async_call(
        FAN_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"


@pytest.mark.parametrize(
    ("config_yaml_fixture"),
    [
        (f"{FIXTURES}/fan-off.yaml"),
        (f"{FIXTURES}/fan-on.yaml"),
        (f"{FIXTURES}/fan-oscillating.yaml"),
    ],
)
async def test_fan_device_state(
    hass: HomeAssistant,
    setup_integration: None,
    config_entry: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test a fan with restorable state."""

    state = hass.states.get("fan.counter_fan")
    assert state
    assert (state.state, state.attributes) == snapshot


@pytest.mark.parametrize(
    "config_yaml",
    [
        """
entities:
  - name: Bedroom Fan
    id: fan.bedroom_fan
    state: "off"
    attributes:
      supported_features:
        - fan.FanEntityFeature.SET_SPEED
        - fan.FanEntityFeature.PRESET_MODE
        - fan.FanEntityFeature.TURN_ON
        - fan.FanEntityFeature.TURN_OFF
      device_class: fan
      preset_modes:
        - auto
        - sleep
"""
    ],
)
async def test_fan_turn_on_args_and_preset_modes(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test fan preset_modes, unsupported device_class filtering, and turn_on args."""
    entity_id = "fan.bedroom_fan"

    state = hass.states.get(entity_id)
    assert state
    assert state.state == "off"
    assert state.attributes["preset_modes"] == ["auto", "sleep"]
    assert state.attributes["preset_mode"] is None
    assert state.attributes["percentage"] == 0

    steps: list[tuple[str, dict[str, object], str, int, str | None]] = [
        (SERVICE_TURN_ON, {ATTR_PRESET_MODE: "auto"}, "on", 0, "auto"),
        (SERVICE_TURN_OFF, {}, "off", 0, None),
        (SERVICE_TURN_ON, {ATTR_PERCENTAGE: 40}, "on", 40, None),
        (SERVICE_TURN_OFF, {}, "off", 0, None),
        (
            SERVICE_TURN_ON,
            {ATTR_PERCENTAGE: 75, ATTR_PRESET_MODE: "sleep"},
            "on",
            75,
            "sleep",
        ),
        (SERVICE_TURN_OFF, {}, "off", 0, None),
    ]
    for service, data, expected_state, expected_pct, expected_preset in steps:
        await hass.services.async_call(
            FAN_DOMAIN,
            service,
            service_data={ATTR_ENTITY_ID: entity_id, **data},
            blocking=True,
        )
        await hass.async_block_till_done()
        state = hass.states.get(entity_id)
        assert state
        assert state.state == expected_state
        assert state.attributes["percentage"] == expected_pct
        assert state.attributes["preset_mode"] == expected_preset
