"""Test Synthetic Home number."""

from typing import Any

import pytest

from homeassistant.components.number import (
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.number import SyntheticHomeNumber

TEMP_YAML = """---
entities:
  - name: Temperature Setting
    id: number.temp
    state: 22
    attributes:
      device_class: number.NumberDeviceClass.TEMPERATURE
      mode: box
      native_min_value: 15
      native_max_value: 35
      native_step: 0.5
      native_unit_of_measurement: "°C"
"""

PLAIN_DEVICE_CLASS_YAML = """---
entities:
  - name: Offset
    id: number.offset
    state: -5
    attributes:
      device_class: temperature
      mode: slider
      native_min_value: -10
      native_max_value: 0
      native_unit_of_measurement: "°C"
"""


def _dummy_entity() -> ParsedEntity:
    return ParsedEntity(
        platform="number",
        entity_id="number.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up number platform."""
    return [Platform.NUMBER]


@pytest.mark.parametrize(
    "config_yaml",
    ["entities: [{name: Volume, id: number.volume}]"],
)
async def test_number_defaults_and_set_value(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test default attributes and set_value service."""
    state = hass.states.get("number.volume")
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Volume",
        "mode": "auto",
        "min": 0.0,
        "max": 100.0,
        "step": 1.0,
    }

    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={ATTR_ENTITY_ID: "number.volume", ATTR_VALUE: 42.5},
        blocking=True,
    )
    state = hass.states.get("number.volume")
    assert state
    assert state.state == "42.5"


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        pytest.param(
            "entities: [{name: Level, id: number.level, state: 22.5}]",
            "22.5",
            id="state_float",
        ),
        pytest.param(
            "entities: [{name: Level, id: number.level, state: 0}]",
            "0.0",
            id="state_zero",
        ),
        pytest.param(
            "entities: [{name: Level, id: number.level, state: unknown}]",
            "unknown",
            id="state_unknown",
        ),
        pytest.param(
            "entities: [{name: Level, id: number.level, state: unavailable}]",
            "unknown",
            id="state_unavailable",
        ),
        pytest.param(
            "entities: [{name: Level, id: number.level, attributes: {native_value: 42}}]",
            "42.0",
            id="native_value_int",
        ),
        pytest.param(
            "entities: [{name: Level, id: number.level, state: 10, attributes: {native_value: 20}}]",
            "20.0",
            id="native_value_overrides_state",
        ),
        pytest.param(
            "entities: [{name: Level, id: number.level, state: 10, attributes: {native_value: 0}}]",
            "0.0",
            id="zero_native_value_overrides_state",
        ),
        pytest.param(
            "entities: [{name: Level, id: number.level, state: 10, attributes: {native_value: unknown}}]",
            "unknown",
            id="unknown_native_value_overrides_state",
        ),
    ],
)
async def test_number_initial_value(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test initial value resolution from state and native_value."""
    state = hass.states.get("number.level")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize(
    (
        "config_yaml",
        "entity_id",
        "expected_state",
        "expected_attributes",
        "new_value",
        "expected_new_state",
    ),
    [
        pytest.param(
            TEMP_YAML,
            "number.temp",
            "22.0",
            {
                "friendly_name": "Temperature Setting",
                "device_class": "temperature",
                "mode": "box",
                "min": 15.0,
                "max": 35.0,
                "step": 0.5,
                "unit_of_measurement": "°C",
            },
            24.5,
            "24.5",
            id="dotted_device_class_box",
        ),
        pytest.param(
            PLAIN_DEVICE_CLASS_YAML,
            "number.offset",
            "-5.0",
            {
                "friendly_name": "Offset",
                "device_class": "temperature",
                "mode": "slider",
                "min": -10.0,
                "max": 0.0,
                "step": 1.0,
                "unit_of_measurement": "°C",
            },
            -2,
            "-2.0",
            id="plain_device_class_slider_zero_max",
        ),
    ],
)
async def test_number_attributes_and_valid_update(
    hass: HomeAssistant,
    setup_integration: None,
    entity_id: str,
    expected_state: str,
    expected_attributes: dict[str, Any],
    new_value: float,
    expected_new_state: str,
) -> None:
    """Test device_class, mode, bounds, step, unit, and valid updates."""
    state = hass.states.get(entity_id)
    assert state
    assert state.state == expected_state
    assert state.attributes == expected_attributes

    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={ATTR_ENTITY_ID: entity_id, ATTR_VALUE: new_value},
        blocking=True,
    )
    state = hass.states.get(entity_id)
    assert state
    assert state.state == expected_new_state


@pytest.fixture(name="us_units")
def mock_set_units(hass: HomeAssistant) -> None:
    """Fixture to set US customary units."""
    hass.config.units = US_CUSTOMARY_SYSTEM


@pytest.mark.parametrize("config_yaml", [TEMP_YAML])
async def test_number_us_unit_conversion(
    hass: HomeAssistant, us_units: None, setup_integration: None
) -> None:
    """Test temperature unit conversion and set_value round-trip under US units."""
    state = hass.states.get("number.temp")
    assert state
    assert state.state == "71.6"
    assert state.attributes == {
        "friendly_name": "Temperature Setting",
        "device_class": "temperature",
        "mode": "box",
        "min": 59.0,
        "max": 95.0,
        "step": 0.5,
        "unit_of_measurement": "°F",
    }

    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={ATTR_ENTITY_ID: "number.temp", ATTR_VALUE: 68},
        blocking=True,
    )
    state = hass.states.get("number.temp")
    assert state
    assert state.state == "68.0"


@pytest.mark.parametrize("config_yaml", [TEMP_YAML])
@pytest.mark.parametrize(
    "invalid_value",
    [
        pytest.param(10, id="below_min"),
        pytest.param(40, id="above_max"),
    ],
)
async def test_number_range_validation(
    hass: HomeAssistant, setup_integration: None, invalid_value: float
) -> None:
    """Test Home Assistant rejects values outside min and max bounds."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            service_data={ATTR_ENTITY_ID: "number.temp", ATTR_VALUE: invalid_value},
            blocking=True,
        )
    state = hass.states.get("number.temp")
    assert state
    assert state.state == "22.0"


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        pytest.param({"mode": "invalid"}, "invalid", id="invalid_mode"),
        pytest.param({"device_class": "invalid"}, "invalid", id="invalid_device_class"),
    ],
)
def test_number_invalid_enum_attributes(kwargs: dict[str, Any], match: str) -> None:
    """Test invalid mode and device_class raise ValueError."""
    with pytest.raises(ValueError, match=match):
        SyntheticHomeNumber(_dummy_entity(), **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        pytest.param({"state": True}, id="state_bool"),
        pytest.param({"native_value": True}, id="native_value_bool"),
        pytest.param({"native_min_value": True}, id="native_min_value_bool"),
        pytest.param({"native_max_value": False}, id="native_max_value_bool"),
        pytest.param({"native_step": True}, id="native_step_bool"),
    ],
)
def test_number_rejects_bool_values(kwargs: dict[str, Any]) -> None:
    """Test boolean numeric values raise TypeError instead of coercing to 1.0/0.0."""
    with pytest.raises(TypeError, match="Expected numeric value"):
        SyntheticHomeNumber(_dummy_entity(), **kwargs)


def test_number_platform_registered() -> None:
    """Test that the number platform is loaded by the integration."""
    assert Platform.NUMBER in PLATFORMS
