"""Test Synthetic Home humidifier platform."""

import pytest

from homeassistant.components.humidifier import (
    ATTR_HUMIDITY,
    ATTR_MODE,
    DOMAIN as HUMIDIFIER_DOMAIN,
    SERVICE_SET_HUMIDITY,
    SERVICE_SET_MODE,
    HumidifierEntityFeature,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    Platform,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

HUMIDIFIER_YAML = """---
entities:
  - name: Bedroom Humidifier
    id: humidifier.bedroom_humidifier
    state: "on"
    attributes:
      device_class: humidifier.HumidifierDeviceClass.HUMIDIFIER
      supported_features:
        - humidifier.HumidifierEntityFeature.MODES
      target_humidity: 45
      current_humidity: 38
      min_humidity: 30
      max_humidity: 80
      mode: normal
      available_modes:
        - normal
        - eco
        - sleep
      action: humidifying
"""


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.HUMIDIFIER]


@pytest.mark.parametrize("config_yaml", [HUMIDIFIER_YAML])
async def test_humidifier(hass: HomeAssistant, setup_integration: None) -> None:
    """Test humidifier initialization and actions."""
    entity_id = "humidifier.bedroom_humidifier"

    state = hass.states.get(entity_id)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "friendly_name": "Bedroom Humidifier",
        "device_class": "humidifier",
        "supported_features": HumidifierEntityFeature.MODES,
        "humidity": 45,
        "current_humidity": 38,
        "min_humidity": 30,
        "max_humidity": 80,
        "mode": "normal",
        "available_modes": ["normal", "eco", "sleep"],
        "action": "humidifying",
    }

    steps: list[tuple[str, dict[str, object], str, int, str, str]] = [
        (SERVICE_SET_HUMIDITY, {ATTR_HUMIDITY: 55}, "on", 55, "normal", "humidifying"),
        (SERVICE_SET_MODE, {ATTR_MODE: "sleep"}, "on", 55, "sleep", "humidifying"),
        (SERVICE_TURN_OFF, {}, "off", 55, "sleep", "off"),
        (SERVICE_TURN_ON, {}, "on", 55, "sleep", "humidifying"),
    ]
    for (
        service,
        data,
        expected_state,
        expected_humidity,
        expected_mode,
        action,
    ) in steps:
        await hass.services.async_call(
            HUMIDIFIER_DOMAIN,
            service,
            service_data={ATTR_ENTITY_ID: entity_id, **data},
            blocking=True,
        )
        await hass.async_block_till_done()
        state = hass.states.get(entity_id)
        assert state
        assert state.state == expected_state
        assert state.attributes["humidity"] == expected_humidity
        assert state.attributes["mode"] == expected_mode
        assert state.attributes["action"] == action


@pytest.mark.parametrize("config_yaml", [HUMIDIFIER_YAML])
@pytest.mark.parametrize("humidity", [20, 85])
async def test_humidifier_set_humidity_out_of_range(
    hass: HomeAssistant, setup_integration: None, humidity: int
) -> None:
    """Test set_humidity rejects values outside configured bounds."""
    entity_id = "humidifier.bedroom_humidifier"

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            HUMIDIFIER_DOMAIN,
            SERVICE_SET_HUMIDITY,
            service_data={ATTR_ENTITY_ID: entity_id, ATTR_HUMIDITY: humidity},
            blocking=True,
        )

    state = hass.states.get(entity_id)
    assert state
    assert state.attributes["humidity"] == 45


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Basement Dehumidifier
    id: humidifier.basement_dehumidifier
    attributes:
      device_class: humidifier.HumidifierDeviceClass.DEHUMIDIFIER
      is_on: true
      humidity: 55
  - name: Precedence Humidifier
    id: humidifier.precedence_humidifier
    state: "off"
    attributes:
      is_on: true
      target_humidity: 0
      humidity: 60
  - name: Unquoted On Humidifier
    id: humidifier.unquoted_on
    state: on
  - name: Unquoted True Humidifier
    id: humidifier.unquoted_true
    state: true
  - name: Unquoted Off Humidifier
    id: humidifier.unquoted_off
    state: off
    attributes:
      supported_features:
        - humidifier.HumidifierEntityFeature.MODES
  - name: Unquoted False Humidifier
    id: humidifier.unquoted_false
    state: false
  - name: Unknown State Humidifier
    id: humidifier.unknown_state
    state: unknown
"""
    ],
)
async def test_humidifier_defaults_aliases_and_states(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test defaults, humidity alias, overrides, and YAML state coercion."""
    dehumidifier = hass.states.get("humidifier.basement_dehumidifier")
    assert dehumidifier
    assert dehumidifier.state == "on"
    assert dehumidifier.attributes == {
        "friendly_name": "Basement Dehumidifier",
        "device_class": "dehumidifier",
        "supported_features": 0,
        "humidity": 55,
        "min_humidity": 0,
        "max_humidity": 100,
    }

    precedence = hass.states.get("humidifier.precedence_humidifier")
    assert precedence
    assert precedence.state == "on"
    assert precedence.attributes["humidity"] == 0

    for entity_id, expected_state in (
        ("humidifier.unquoted_on", "on"),
        ("humidifier.unquoted_true", "on"),
        ("humidifier.unquoted_off", "off"),
        ("humidifier.unquoted_false", "off"),
        ("humidifier.unknown_state", "unknown"),
    ):
        state = hass.states.get(entity_id)
        assert state
        assert state.state == expected_state

    modes_unset = hass.states.get("humidifier.unquoted_off")
    assert modes_unset
    assert modes_unset.attributes["mode"] is None
    assert modes_unset.attributes["available_modes"] is None
