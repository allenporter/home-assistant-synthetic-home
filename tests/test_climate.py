"""Test Synthetic Home climate entity."""

import pytest
from syrupy import SnapshotAssertion

from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.components.climate import (
    ATTR_FAN_MODE,
    ATTR_HUMIDITY,
    ATTR_HVAC_MODE,
    ATTR_PRESET_MODE,
    ATTR_SWING_HORIZONTAL_MODE,
    ATTR_SWING_MODE,
    DOMAIN as CLIMATE_DOMAIN,
    SERVICE_SET_FAN_MODE,
    SERVICE_SET_HUMIDITY,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_SET_SWING_HORIZONTAL_MODE,
    SERVICE_SET_SWING_MODE,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar, device_registry as dr

from pytest_homeassistant.common import MockConfigEntry

from custom_components.synthetic_home.climate import SyntheticHomeClimate
from custom_components.synthetic_home.model import ParsedEntity

from .conftest import FIXTURES

TEST_ENTITY = "climate.family_room"


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up switch platform."""
    return [Platform.CLIMATE]


@pytest.mark.parametrize(
    ("config_yaml_fixture"),
    [f"{FIXTURES}/hvac-example.yaml"],
)
async def test_climate_hvac_entity(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test an HVAC device."""

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Family Room",
        "current_temperature": 16.7,
        "fan_mode": None,
        "fan_modes": ["low", "high", "off"],
        "hvac_action": "off",
        "hvac_modes": ["off", "cool", "heat", "auto"],
        "max_temp": 35,
        "min_temp": 7,
        "supported_features": 394,
        "target_temp_high": None,
        "target_temp_low": None,
        "temperature_unit": "°C",
    }
    attributes = dict(state.attributes)

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: TEST_ENTITY, ATTR_HVAC_MODE: "heat"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "heat"
    assert state.attributes == attributes

    device_registry = dr.async_get(hass)
    assert len(device_registry.devices) == 1
    device = next(iter(device_registry.devices))
    area_registry = ar.async_get(hass)
    assert device.area_id is not None
    area = area_registry.async_get_area(device.area_id)
    assert area is not None
    assert area.name == "Family room"
    assert device.name == "Family Room"
    assert device.manufacturer == "Nest"
    assert device.sw_version == "1.0.0"


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/heat-pump-example.yaml", "climate.family_room")],
)
async def test_heat_pump(
    hass: HomeAssistant,
    setup_integration: None,
    test_entity: str,
) -> None:
    """Test a heat pump climate entity."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Family Room",
        "current_temperature": 15.6,
        "fan_mode": None,
        "fan_modes": ["low", "high", "off"],
        "hvac_action": "off",
        "hvac_modes": ["heat", "off"],
        "max_temp": 35,
        "min_temp": 7,
        "supported_features": 392,
        "temperature_unit": "°C",
    }
    attributes = dict(state.attributes)

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: TEST_ENTITY, ATTR_HVAC_MODE: "heat"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "heat"
    assert state.attributes == attributes


@pytest.mark.parametrize(
    ("config_yaml_fixture"),
    [
        (f"{FIXTURES}/hvac-cooling.yaml"),
        (f"{FIXTURES}/hvac-off.yaml"),
        (f"{FIXTURES}/hvac-very-low.yaml"),
    ],
)
async def test_hvac_device_state(
    hass: HomeAssistant,
    setup_integration: None,
    config_entry: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test an HVAC device with restorable state."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert (state.state, state.attributes) == snapshot


@pytest.mark.parametrize(
    ("config_yaml_fixture"),
    [f"{FIXTURES}/hvac-example.yaml"],
)
async def test_climate_set_fan_mode(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test setting the fan mode updates the fan_mode state attribute."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.attributes["fan_mode"] is None

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_FAN_MODE,
        {ATTR_ENTITY_ID: TEST_ENTITY, ATTR_FAN_MODE: "high"},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.attributes["fan_mode"] == "high"


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Smart Thermostat
    id: climate.smart_thermostat
    state: auto
    attributes:
      supported_features:
        - climate.ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
        - climate.ClimateEntityFeature.TARGET_HUMIDITY
        - climate.ClimateEntityFeature.PRESET_MODE
        - climate.ClimateEntityFeature.SWING_MODE
        - climate.ClimateEntityFeature.SWING_HORIZONTAL_MODE
      hvac_modes:
        - "off"
        - auto
        - heat
        - cool
      target_temperature_high: 76
      target_temperature_low: 68
      current_humidity: 45
      target_humidity: 50
      preset_modes:
        - eco
        - away
        - comfort
      preset_mode: eco
      swing_modes:
        - "off"
        - vertical
      swing_mode: "off"
      swing_horizontal_modes:
        - "off"
        - auto
      swing_horizontal_mode: "off"
  - name: Exported Thermostat
    id: climate.exported_thermostat
    state: auto
    attributes:
      supported_features:
        - climate.ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
        - climate.ClimateEntityFeature.TARGET_HUMIDITY
      hvac_modes:
        - "off"
        - auto
      temperature_unit: "°C"
      target_temp_high: 25
      target_temp_low: 20
      humidity: 48
"""
    ],
)
async def test_climate_modern_attributes_and_services(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test preset, swing, humidity, temperature range, and exported alias attributes."""
    entity_id = "climate.smart_thermostat"
    state = hass.states.get(entity_id)
    assert state
    assert state.state == "auto"
    assert state.attributes["preset_modes"] == ["eco", "away", "comfort"]
    assert state.attributes["preset_mode"] == "eco"
    assert state.attributes["swing_modes"] == ["off", "vertical"]
    assert state.attributes["swing_mode"] == "off"
    assert state.attributes["swing_horizontal_modes"] == ["off", "auto"]
    assert state.attributes["swing_horizontal_mode"] == "off"
    assert state.attributes["current_humidity"] == 45
    assert state.attributes["humidity"] == 50
    # Default native unit is Fahrenheit (68/76 °F -> 20.0/24.4 °C in HA default metric config).
    assert state.attributes["target_temp_low"] == 20.0
    assert state.attributes["target_temp_high"] == 24.4

    exported_state = hass.states.get("climate.exported_thermostat")
    assert exported_state
    assert exported_state.attributes["target_temp_high"] == 25
    assert exported_state.attributes["target_temp_low"] == 20
    assert exported_state.attributes["humidity"] == 48

    for service, attr, value in (
        (SERVICE_SET_PRESET_MODE, ATTR_PRESET_MODE, "away"),
        (SERVICE_SET_SWING_MODE, ATTR_SWING_MODE, "vertical"),
        (SERVICE_SET_SWING_HORIZONTAL_MODE, ATTR_SWING_HORIZONTAL_MODE, "auto"),
        (SERVICE_SET_HUMIDITY, ATTR_HUMIDITY, 55),
    ):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            service,
            {ATTR_ENTITY_ID: entity_id, attr: value},
            blocking=True,
        )
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state
    assert state.attributes["preset_mode"] == "away"
    assert state.attributes["swing_mode"] == "vertical"
    assert state.attributes["swing_horizontal_mode"] == "auto"
    assert state.attributes["humidity"] == 55


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        ("entities: [{name: Thermostat, id: climate.test, state: unknown}]", "unknown"),
        (
            "entities: [{name: Thermostat, id: climate.test, state: unavailable}]",
            "unknown",
        ),
        (
            "entities: [{name: Thermostat, id: climate.test, state: unknown,"
            " attributes: {hvac_mode: heat}}]",
            "heat",
        ),
        (
            "entities: [{name: Thermostat, id: climate.test, state: unavailable,"
            " attributes: {hvac_mode: cool}}]",
            "cool",
        ),
    ],
    ids=[
        "state_unknown",
        "state_unavailable",
        "unknown_falls_back_to_hvac_mode",
        "unavailable_falls_back_to_hvac_mode",
    ],
)
async def test_climate_initial_unknown_states(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test unknown and unavailable states fall back to hvac_mode or unknown."""
    state = hass.states.get("climate.test")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize("raw_state", ["invalid", ""], ids=["invalid", "empty"])
def test_climate_invalid_state(raw_state: str) -> None:
    """Test invalid climate state raises ValueError."""
    entity = ParsedEntity(
        platform=CLIMATE_DOMAIN,
        entity_id="climate.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=raw_state,
        attributes={},
    )
    with pytest.raises(ValueError):
        SyntheticHomeClimate(entity, state=entity.state)
