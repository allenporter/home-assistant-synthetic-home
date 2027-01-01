"""Test Synthetic Home water_heater entity."""

from typing import Any

import probatio
import pytest

from homeassistant.components.water_heater import (
    ATTR_AWAY_MODE,
    ATTR_OPERATION_MODE,
    DOMAIN as WATER_HEATER_DOMAIN,
    SERVICE_SET_AWAY_MODE,
    SERVICE_SET_OPERATION_MODE,
    SERVICE_SET_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, Platform
from homeassistant.core import HomeAssistant

from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.water_heater import map_attributes

TEST_ENTITY = "water_heater.main_water_heater"

MAIN_WATER_HEATER_YAML = """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: eco
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.TARGET_TEMPERATURE
        - water_heater.WaterHeaterEntityFeature.OPERATION_MODE
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
        - water_heater.WaterHeaterEntityFeature.ON_OFF
      temperature_unit: "°C"
      unit_of_measurement: "°F"
      current_temperature: 48.0
      target_temperature: 50.0
      target_temperature_high: 60.0
      target_temperature_low: 45.0
      operation_list:
        - eco
        - electric
        - performance
        - "off"
      is_away_mode_on: false
"""


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up water_heater platform."""
    return [Platform.WATER_HEATER]


@pytest.mark.parametrize("config_yaml", [MAIN_WATER_HEATER_YAML])
async def test_water_heater_initial_state(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test water heater initial state and attributes."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "eco"
    assert state.attributes == {
        "friendly_name": "Main Water Heater",
        "supported_features": 15,
        "temperature_unit": "°C",
        "min_temp": 43.3,
        "max_temp": 60.0,
        "current_temperature": 48.0,
        "temperature": 50.0,
        "target_temp_high": 60.0,
        "target_temp_low": 45.0,
        "operation_list": ["eco", "electric", "performance", "off"],
        "operation_mode": "eco",
        "away_mode": "off",
    }


@pytest.mark.parametrize("config_yaml", [MAIN_WATER_HEATER_YAML])
@pytest.mark.parametrize(
    ("service", "service_data", "expected_state", "expected_attrs"),
    [
        (
            SERVICE_SET_TEMPERATURE,
            {ATTR_TEMPERATURE: 55.0},
            "eco",
            {"temperature": 55.0},
        ),
        (
            SERVICE_SET_TEMPERATURE,
            {ATTR_TEMPERATURE: 58.0, ATTR_OPERATION_MODE: "performance"},
            "performance",
            {"temperature": 58.0, "operation_mode": "performance"},
        ),
        (
            SERVICE_SET_OPERATION_MODE,
            {ATTR_OPERATION_MODE: "electric"},
            "electric",
            {"operation_mode": "electric"},
        ),
        (
            SERVICE_TURN_OFF,
            {},
            "off",
            {"operation_mode": "off"},
        ),
    ],
    ids=[
        "set_temperature",
        "set_temperature_and_operation_mode",
        "set_operation_mode",
        "turn_off",
    ],
)
async def test_water_heater_services(
    hass: HomeAssistant,
    setup_integration: None,
    service: str,
    service_data: dict[str, Any],
    expected_state: str,
    expected_attrs: dict[str, Any],
) -> None:
    """Test water heater service calls update state and attributes."""
    await hass.services.async_call(
        WATER_HEATER_DOMAIN,
        service,
        {ATTR_ENTITY_ID: TEST_ENTITY, **service_data},
        blocking=True,
    )
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == expected_state
    for attr, expected in expected_attrs.items():
        assert state.attributes[attr] == expected


@pytest.mark.parametrize(
    ("config_yaml", "away_mode", "expected_away"),
    [
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: eco
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
      is_away_mode_on: false
""",
            True,
            "on",
        ),
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: eco
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
      is_away_mode_on: true
""",
            False,
            "off",
        ),
    ],
    ids=["turn_away_on", "turn_away_off"],
)
async def test_water_heater_set_away_mode(
    hass: HomeAssistant,
    setup_integration: None,
    away_mode: bool,
    expected_away: str,
) -> None:
    """Test toggling water heater away mode."""
    await hass.services.async_call(
        WATER_HEATER_DOMAIN,
        SERVICE_SET_AWAY_MODE,
        {ATTR_ENTITY_ID: TEST_ENTITY, ATTR_AWAY_MODE: away_mode},
        blocking=True,
    )
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.attributes["away_mode"] == expected_away


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: "off"
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.ON_OFF
""",
            "eco",
        ),
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: "off"
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.OPERATION_MODE
        - water_heater.WaterHeaterEntityFeature.ON_OFF
      operation_list:
        - electric
        - eco
        - "off"
""",
            "eco",
        ),
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: "off"
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.OPERATION_MODE
        - water_heater.WaterHeaterEntityFeature.ON_OFF
      operation_list:
        - heat_pump
        - electric
        - "off"
""",
            "heat_pump",
        ),
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: "off"
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.OPERATION_MODE
        - water_heater.WaterHeaterEntityFeature.ON_OFF
      operation_list:
        - "off"
""",
            "on",
        ),
    ],
    ids=["no_operation_list", "eco_in_list", "first_non_off_fallback", "only_off_mode"],
)
async def test_water_heater_turn_on(
    hass: HomeAssistant,
    setup_integration: None,
    expected_state: str,
) -> None:
    """Test turning on selects eco when supported, else first non-off mode or on."""
    await hass.services.async_call(
        WATER_HEATER_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Exported Water Heater
    id: water_heater.exported_water_heater
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.TARGET_TEMPERATURE
        - water_heater.WaterHeaterEntityFeature.OPERATION_MODE
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
      temperature: 122
      target_temp_high: 140
      target_temp_low: 104
      operation_mode: heat_pump
      operation_list:
        - heat_pump
        - electric
        - "off"
      away_mode: "ON"
"""
    ],
)
async def test_water_heater_exported_attributes_default_fahrenheit(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test exported HA attribute aliases and default Fahrenheit unit conversion."""
    state = hass.states.get("water_heater.exported_water_heater")
    assert state
    assert state.state == "heat_pump"
    # Default native unit is Fahrenheit (122/140/104 °F -> 50.0/60.0/40.0 °C).
    assert state.attributes["temperature"] == 50.0
    assert state.attributes["target_temp_high"] == 60.0
    assert state.attributes["target_temp_low"] == 40.0
    assert state.attributes["operation_mode"] == "heat_pump"
    assert state.attributes["away_mode"] == "on"


@pytest.mark.parametrize(
    ("config_yaml", "expected_away"),
    [
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: eco
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
      away_mode: "on"
""",
            "on",
        ),
        (
            """---
entities:
  - name: Main Water Heater
    id: water_heater.main_water_heater
    state: eco
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
      away_mode: "off"
""",
            "off",
        ),
    ],
    ids=["away_on", "away_off"],
)
async def test_water_heater_exported_away_mode(
    hass: HomeAssistant, setup_integration: None, expected_away: str
) -> None:
    """Test exported away_mode strings parse via Home Assistant boolean coercion."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.attributes["away_mode"] == expected_away


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Canonical Precedence Water Heater
    id: water_heater.canonical_water_heater
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.TARGET_TEMPERATURE
        - water_heater.WaterHeaterEntityFeature.OPERATION_MODE
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
      unit_of_measurement: "°C"
      temperature: 45.0
      target_temperature: 52.0
      operation_mode: "off"
      current_operation: electric
      away_mode: "bogus"
      is_away_mode_on: true
      operation_list:
        - electric
        - "off"
"""
    ],
)
async def test_water_heater_canonical_attributes_precedence(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test canonical keys win over earlier aliases and unit_of_measurement works."""
    state = hass.states.get("water_heater.canonical_water_heater")
    assert state
    assert state.state == "electric"
    assert state.attributes["operation_mode"] == "electric"
    assert state.attributes["temperature"] == 52.0
    assert state.attributes["away_mode"] == "on"


def test_map_attributes_rejects_invalid_away_mode() -> None:
    """Test invalid exported away_mode strings fail loudly instead of coercing to False."""
    entity = ParsedEntity(
        platform=WATER_HEATER_DOMAIN,
        entity_id=TEST_ENTITY,
        name="Main Water Heater",
        device_info=None,
        area_name=None,
        state="eco",
        attributes={"away_mode": "bogus"},
    )
    with pytest.raises(probatio.Invalid):
        map_attributes(entity)
