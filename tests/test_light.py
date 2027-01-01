"""Test Synthetic Home switch."""

import pytest
from syrupy import SnapshotAssertion

from homeassistant.const import Platform
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ATTR_FLASH,
    ATTR_HS_COLOR,
    ATTR_RGBW_COLOR,
    ATTR_RGBWW_COLOR,
    ATTR_TRANSITION,
    ATTR_XY_COLOR,
    DEFAULT_MAX_KELVIN,
    DEFAULT_MIN_KELVIN,
    DOMAIN as LIGHT_DOMAIN,
    LightEntityFeature,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant

from pytest_homeassistant.common import MockConfigEntry

from .conftest import FIXTURES

TEST_FIXTURE_FILE = f"{FIXTURES}/light-example.yaml"
TEST_ENTITY = "light.family_room"


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up switch platform."""
    return [Platform.LIGHT]


@pytest.mark.parametrize(
    "config_yaml_fixture",
    [f"{FIXTURES}/light-example.yaml"],
)
async def test_light(hass: HomeAssistant, setup_integration: None) -> None:
    """Test light entity."""

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Family Room",
        "color_mode": None,
        "supported_color_modes": ["onoff"],
        "supported_features": 0,
    }

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "off"

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "friendly_name": "Family Room",
        "color_mode": "onoff",
        "supported_color_modes": ["onoff"],
        "supported_features": 0,
    }


@pytest.mark.parametrize(
    "config_yaml_fixture",
    [f"{FIXTURES}/light-dimmable.yaml"],
)
async def test_dimmable_light(hass: HomeAssistant, setup_integration: None) -> None:
    """Test a dimmable light entity."""

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "brightness": 30,
        "friendly_name": "Family Room",
        "color_mode": "brightness",
        "supported_color_modes": ["brightness"],
        "supported_features": 0,
    }

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "off"

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "brightness": 30,
        "friendly_name": "Family Room",
        "color_mode": "brightness",
        "supported_color_modes": ["brightness"],
        "supported_features": 0,
    }

    # Lower brightness
    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, ATTR_BRIGHTNESS: 15},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "brightness": 15,
        "friendly_name": "Family Room",
        "color_mode": "brightness",
        "supported_color_modes": ["brightness"],
        "supported_features": 0,
    }


@pytest.mark.parametrize(
    "config_yaml_fixture",
    [f"{FIXTURES}/light-rgbw.yaml"],
)
async def test_rgbw_light(hass: HomeAssistant, setup_integration: None) -> None:
    """Test a light entity with rgbw color mode."""

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "brightness": None,
        "friendly_name": "Family Room",
        "color_mode": None,
        "hs_color": None,
        "rgb_color": None,
        "rgbw_color": None,
        "supported_color_modes": ["rgbw"],
        "supported_features": 0,
        "xy_color": None,
    }

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "off"

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "brightness": None,
        "friendly_name": "Family Room",
        "color_mode": "rgbw",
        "hs_color": (60, 49.804),
        "rgb_color": (255, 255, 128),
        "rgbw_color": (255, 255, 0, 255),
        "supported_color_modes": ["rgbw"],
        "supported_features": 0,
        "xy_color": (0.406, 0.458),
    }

    # Change light color
    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, ATTR_RGBW_COLOR: (0, 0, 255, 255)},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "brightness": None,
        "friendly_name": "Family Room",
        "color_mode": "rgbw",
        "hs_color": (240.0, 49.804),
        "rgb_color": (128, 128, 255),
        "rgbw_color": (0, 0, 255, 255),
        "supported_color_modes": ["rgbw"],
        "supported_features": 0,
        "xy_color": (0.213, 0.159),
    }


@pytest.mark.parametrize(
    "config_yaml_fixture",
    [f"{FIXTURES}/garage-door-example.yaml"],
)
async def test_garage_door(hass: HomeAssistant, setup_integration: None) -> None:
    """Test light entity."""

    state = hass.states.get("light.garage_door")
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Garage Door",
        "color_mode": None,
        "supported_color_modes": ["onoff"],
        "supported_features": 0,
    }


@pytest.mark.parametrize(
    ("config_yaml_fixture", "expected_state"),
    [
        (f"{FIXTURES}/light-on.yaml", "on"),
        (f"{FIXTURES}/light-off.yaml", "off"),
    ],
)
async def test_restorable_attributes(
    hass: HomeAssistant,
    setup_integration: None,
    config_entry: MockConfigEntry,
    config_yaml_fixture: str,
    expected_state: str,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the loading evaluation states for a specific device."""

    state = hass.states.get("light.family_room")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Tunable HS Light
    id: light.tunable_hs
    state: "on"
    attributes:
      supported_color_modes:
        - color_temp
        - hs
      color_mode: hs
      hs_color:
        - 120
        - 75
      min_color_temp_kelvin: 2700
      max_color_temp_kelvin: 6000
  - name: Default Kelvin Light
    id: light.default_kelvin
    state: "on"
    attributes:
      supported_color_modes:
        - color_temp
      color_mode: color_temp
      color_temp_kelvin: 3000
"""
    ],
)
async def test_color_temp_and_hs_light(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test color_temp_kelvin bounds, defaults, hs_color, and mode switching."""
    state = hass.states.get("light.tunable_hs")
    assert state
    assert state.state == "on"
    assert state.attributes["supported_color_modes"] == ["color_temp", "hs"]
    assert state.attributes["color_mode"] == "hs"
    assert state.attributes["hs_color"] == (120.0, 75.0)
    assert state.attributes["color_temp_kelvin"] is None
    assert state.attributes["min_color_temp_kelvin"] == 2700
    assert state.attributes["max_color_temp_kelvin"] == 6000

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "light.tunable_hs", ATTR_COLOR_TEMP_KELVIN: 4500},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("light.tunable_hs")
    assert state
    assert state.attributes["color_mode"] == "color_temp"
    assert state.attributes["color_temp_kelvin"] == 4500

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "light.tunable_hs", ATTR_HS_COLOR: (240.0, 50.0)},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("light.tunable_hs")
    assert state
    assert state.attributes["color_mode"] == "hs"
    assert state.attributes["hs_color"] == (240.0, 50.0)
    assert state.attributes["color_temp_kelvin"] is None

    default_state = hass.states.get("light.default_kelvin")
    assert default_state
    assert default_state.attributes["color_mode"] == "color_temp"
    assert default_state.attributes["color_temp_kelvin"] == 3000
    assert default_state.attributes["min_color_temp_kelvin"] == DEFAULT_MIN_KELVIN
    assert default_state.attributes["max_color_temp_kelvin"] == DEFAULT_MAX_KELVIN


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: XY Light
    id: light.xy_lamp
    state: "on"
    attributes:
      supported_color_modes:
        - xy
      color_mode: xy
      xy_color:
        - 0.3
        - 0.4
  - name: RGBWW Light
    id: light.rgbww_strip
    state: "on"
    attributes:
      supported_color_modes:
        - rgbww
      color_mode: rgbww
      rgbww_color:
        - 255
        - 128
        - 0
        - 200
        - 50
"""
    ],
)
async def test_xy_and_rgbww_light(hass: HomeAssistant, setup_integration: None) -> None:
    """Test xy and rgbww color mode initialization and turn_on updates."""
    xy_state = hass.states.get("light.xy_lamp")
    assert xy_state
    assert xy_state.attributes["color_mode"] == "xy"
    assert xy_state.attributes["xy_color"] == (0.3, 0.4)

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "light.xy_lamp", ATTR_XY_COLOR: (0.5, 0.35)},
        blocking=True,
    )
    await hass.async_block_till_done()
    xy_state = hass.states.get("light.xy_lamp")
    assert xy_state
    assert xy_state.attributes["xy_color"] == (0.5, 0.35)

    rgbww_state = hass.states.get("light.rgbww_strip")
    assert rgbww_state
    assert rgbww_state.attributes["color_mode"] == "rgbww"
    assert rgbww_state.attributes["rgbww_color"] == (255, 128, 0, 200, 50)

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "light.rgbww_strip", ATTR_RGBWW_COLOR: (0, 64, 255, 100, 150)},
        blocking=True,
    )
    await hass.async_block_till_done()
    rgbww_state = hass.states.get("light.rgbww_strip")
    assert rgbww_state
    assert rgbww_state.attributes["rgbww_color"] == (0, 64, 255, 100, 150)


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Effect Light
    id: light.effect_strip
    state: "on"
    attributes:
      supported_color_modes:
        - onoff
      color_mode: onoff
      supported_features:
        - light.LightEntityFeature.EFFECT
        - light.LightEntityFeature.FLASH
        - light.LightEntityFeature.TRANSITION
      effect_list:
        - "off"
        - rainbow
        - pulse
      effect: rainbow
  - name: HS Effect Light
    id: light.hs_effect
    state: "on"
    attributes:
      supported_color_modes:
        - hs
      color_mode: onoff
      supported_features:
        - light.LightEntityFeature.EFFECT
      effect_list:
        - "off"
        - rainbow
      effect: rainbow
"""
    ],
)
async def test_light_effects_and_features(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test effect, effect_list, and EFFECT/FLASH/TRANSITION supported_features."""
    state = hass.states.get("light.effect_strip")
    assert state
    assert (
        state.attributes["supported_features"]
        == LightEntityFeature.EFFECT
        | LightEntityFeature.FLASH
        | LightEntityFeature.TRANSITION
    )
    assert state.attributes["effect_list"] == ["off", "rainbow", "pulse"]
    assert state.attributes["effect"] == "rainbow"

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {
            ATTR_ENTITY_ID: "light.effect_strip",
            ATTR_EFFECT: "pulse",
            ATTR_FLASH: "short",
            ATTR_TRANSITION: 2.5,
        },
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("light.effect_strip")
    assert state
    assert state.state == "on"
    assert state.attributes["effect"] == "pulse"

    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: "light.effect_strip"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("light.effect_strip")
    assert state
    assert state.state == "off"
    assert state.attributes["effect"] is None

    # Stopping an effect on a color light that used ONOFF restores a supported mode.
    await hass.services.async_call(
        LIGHT_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "light.hs_effect", ATTR_EFFECT: "off"},
        blocking=True,
    )
    await hass.async_block_till_done()
    hs_effect_state = hass.states.get("light.hs_effect")
    assert hs_effect_state
    assert hs_effect_state.attributes["color_mode"] == "hs"
    assert hs_effect_state.attributes["effect"] == "off"
