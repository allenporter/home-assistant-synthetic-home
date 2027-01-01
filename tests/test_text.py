"""Test Synthetic Home text."""

import pytest

from homeassistant.components.text import (
    ATTR_VALUE,
    DOMAIN as TEXT_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.text import SyntheticHomeText

from .conftest import FIXTURES

CODE_YAML = """---
entities:
  - name: Code
    id: text.code
    state: abc
    attributes:
      mode: password
      native_min: 2
      native_max: 5
      pattern: "^[a-z]+$"
"""


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up text platform."""
    return [Platform.TEXT]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/alarm-system-example.yaml", "text.alarm")],
)
async def test_text(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test text entity setup and set_value service."""
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Alarm",
        "mode": "text",
        "min": 0,
        "max": 255,
        "pattern": None,
    }

    await hass.services.async_call(
        TEXT_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={ATTR_ENTITY_ID: test_entity, ATTR_VALUE: "1234"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "1234"


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        pytest.param(
            "entities: [{name: Display, id: text.display, state: hello}]",
            "hello",
            id="state_string",
        ),
        pytest.param(
            "entities: [{name: Pin, id: text.display, attributes: {native_value: 1234}}]",
            "1234",
            id="native_value_int",
        ),
        pytest.param(
            "entities: [{name: Display, id: text.display, state: from_state, attributes: {native_value: from_attr}}]",
            "from_attr",
            id="native_value_overrides_state",
        ),
        pytest.param(
            'entities: [{name: Display, id: text.display, state: from_state, attributes: {native_value: ""}}]',
            "",
            id="empty_native_value_overrides_state",
        ),
    ],
)
async def test_text_initial_value(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test initial value resolution from state and native_value."""
    state = hass.states.get("text.display")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize("config_yaml", [CODE_YAML])
async def test_text_attributes_and_valid_update(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test password mode, length bounds, pattern attributes, and valid updates."""
    state = hass.states.get("text.code")
    assert state
    assert state.state == "abc"
    assert state.attributes == {
        "friendly_name": "Code",
        "mode": "password",
        "min": 2,
        "max": 5,
        "pattern": "^[a-z]+$",
    }

    await hass.services.async_call(
        TEXT_DOMAIN,
        SERVICE_SET_VALUE,
        service_data={ATTR_ENTITY_ID: "text.code", ATTR_VALUE: "xyz"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("text.code")
    assert state
    assert state.state == "xyz"


@pytest.mark.parametrize("config_yaml", [CODE_YAML])
@pytest.mark.parametrize(
    "invalid_value",
    [
        pytest.param("a", id="too_short"),
        pytest.param("abcdef", id="too_long"),
        pytest.param("123", id="pattern_mismatch"),
    ],
)
async def test_text_constraint_validation(
    hass: HomeAssistant, setup_integration: None, invalid_value: str
) -> None:
    """Test Home Assistant rejects values violating min, max, or pattern."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            TEXT_DOMAIN,
            SERVICE_SET_VALUE,
            service_data={ATTR_ENTITY_ID: "text.code", ATTR_VALUE: invalid_value},
            blocking=True,
        )
    state = hass.states.get("text.code")
    assert state
    assert state.state == "abc"


def test_text_invalid_mode() -> None:
    """Test invalid mode raises ValueError."""
    entity = ParsedEntity(
        platform="text",
        entity_id="text.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )
    with pytest.raises(ValueError, match="invalid"):
        SyntheticHomeText(entity, mode="invalid")


def test_text_platform_registered() -> None:
    """Test that the text platform is loaded by the integration."""
    assert Platform.TEXT in PLATFORMS
