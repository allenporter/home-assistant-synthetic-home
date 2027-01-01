"""Test Synthetic Home water_heater entity."""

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


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up water_heater platform."""
    return [Platform.WATER_HEATER]


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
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
    ],
)
async def test_water_heater_entity_and_services(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test water heater attributes and all service calls."""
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

    for service, data, expected_state, expected_attrs in (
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
            SERVICE_SET_AWAY_MODE,
            {ATTR_AWAY_MODE: True},
            "electric",
            {"away_mode": "on"},
        ),
        (
            SERVICE_SET_AWAY_MODE,
            {ATTR_AWAY_MODE: False},
            "electric",
            {"away_mode": "off"},
        ),
        (SERVICE_TURN_OFF, {}, "off", {"operation_mode": "off"}),
        (SERVICE_TURN_ON, {}, "eco", {"operation_mode": "eco"}),
    ):
        await hass.services.async_call(
            WATER_HEATER_DOMAIN,
            service,
            {ATTR_ENTITY_ID: TEST_ENTITY, **data},
            blocking=True,
        )
        state = hass.states.get(TEST_ENTITY)
        assert state
        assert state.state == expected_state
        for attr, expected in expected_attrs.items():
            assert state.attributes[attr] == expected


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
        - water_heater.WaterHeaterEntityFeature.ON_OFF
      temperature: 122
      target_temp_high: 140
      target_temp_low: 104
      operation_mode: heat_pump
      operation_list:
        - heat_pump
        - electric
        - "off"
      away_mode: "ON"
  - name: Canonical Precedence Water Heater
    id: water_heater.canonical_water_heater
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.TARGET_TEMPERATURE
        - water_heater.WaterHeaterEntityFeature.OPERATION_MODE
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
        - water_heater.WaterHeaterEntityFeature.ON_OFF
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
  - name: Away Off Water Heater
    id: water_heater.away_off_water_heater
    state: "off"
    attributes:
      supported_features:
        - water_heater.WaterHeaterEntityFeature.AWAY_MODE
        - water_heater.WaterHeaterEntityFeature.ON_OFF
      away_mode: "off"
"""
    ],
)
async def test_water_heater_exported_attributes_and_defaults(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test exported aliases, precedence, default unit conversion, and turn_on behavior."""
    exported = hass.states.get("water_heater.exported_water_heater")
    assert exported
    assert exported.state == "heat_pump"
    # Default native unit is Fahrenheit (122/140/104 °F -> 50.0/60.0/40.0 °C).
    assert exported.attributes["temperature"] == 50.0
    assert exported.attributes["target_temp_high"] == 60.0
    assert exported.attributes["target_temp_low"] == 40.0
    assert exported.attributes["operation_mode"] == "heat_pump"
    assert exported.attributes["away_mode"] == "on"

    # When eco is absent from operation_list, turn_on picks the first non-off mode.
    await hass.services.async_call(
        WATER_HEATER_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: "water_heater.exported_water_heater"},
        blocking=True,
    )
    await hass.services.async_call(
        WATER_HEATER_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "water_heater.exported_water_heater"},
        blocking=True,
    )
    exported = hass.states.get("water_heater.exported_water_heater")
    assert exported
    assert exported.state == "heat_pump"

    # Canonical keys win even when aliases appear first (including an invalid shadowed alias).
    canonical = hass.states.get("water_heater.canonical_water_heater")
    assert canonical
    assert canonical.state == "electric"
    assert canonical.attributes["operation_mode"] == "electric"
    assert canonical.attributes["temperature"] == 52.0
    assert canonical.attributes["away_mode"] == "on"

    away_off = hass.states.get("water_heater.away_off_water_heater")
    assert away_off
    assert away_off.state == "off"
    assert away_off.attributes["away_mode"] == "off"
    await hass.services.async_call(
        WATER_HEATER_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "water_heater.away_off_water_heater"},
        blocking=True,
    )
    away_off = hass.states.get("water_heater.away_off_water_heater")
    assert away_off
    assert away_off.state == "eco"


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
