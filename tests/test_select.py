"""Test Synthetic Home select platform."""

from typing import Any

import pytest

from homeassistant.components.select import (
    ATTR_CYCLE,
    ATTR_OPTION,
    DOMAIN as SELECT_DOMAIN,
    SERVICE_SELECT_FIRST,
    SERVICE_SELECT_LAST,
    SERVICE_SELECT_NEXT,
    SERVICE_SELECT_OPTION,
    SERVICE_SELECT_PREVIOUS,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.select import SyntheticHomeSelect

from .conftest import FIXTURES

TEST_ENTITY = "select.display_led_mode"


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up select platform."""
    return [Platform.SELECT]


def test_platform_registered() -> None:
    """Test that Platform.SELECT is registered in PLATFORMS."""
    assert Platform.SELECT in PLATFORMS


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/display-led-example.yaml", TEST_ENTITY)],
)
async def test_select_services(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test select entity state and services."""
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "static"
    assert state.attributes == {
        "friendly_name": "Display Led Mode",
        "options": ["scroll", "static", "blink"],
    }

    steps: list[tuple[str, dict[str, Any], str]] = [
        (SERVICE_SELECT_OPTION, {ATTR_OPTION: "blink"}, "blink"),
        (SERVICE_SELECT_NEXT, {ATTR_CYCLE: True}, "scroll"),
        (SERVICE_SELECT_LAST, {}, "blink"),
        (SERVICE_SELECT_NEXT, {ATTR_CYCLE: False}, "blink"),
        (SERVICE_SELECT_PREVIOUS, {}, "static"),
        (SERVICE_SELECT_FIRST, {}, "scroll"),
    ]
    for service, extra_data, expected_state in steps:
        await hass.services.async_call(
            SELECT_DOMAIN,
            service,
            service_data={ATTR_ENTITY_ID: test_entity, **extra_data},
            blocking=True,
        )
        await hass.async_block_till_done()
        state = hass.states.get(test_entity)
        assert state
        assert state.state == expected_state


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/display-led-example.yaml", TEST_ENTITY)],
)
async def test_select_invalid_option(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test selecting an invalid option raises ServiceValidationError."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            SELECT_DOMAIN,
            SERVICE_SELECT_OPTION,
            service_data={ATTR_ENTITY_ID: test_entity, ATTR_OPTION: "invalid"},
            blocking=True,
        )

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "static"


@pytest.mark.parametrize(
    ("config_yaml", "expected_state", "expected_options"),
    [
        pytest.param(
            """
---
entities:
  - name: Mode
    id: select.mode
    state: scroll
    attributes:
      options:
        - scroll
        - static
        - blink
      current_option: blink
""",
            "blink",
            ["scroll", "static", "blink"],
            id="current_option_overrides_state",
        ),
        pytest.param(
            """
---
entities:
  - name: Mode
    id: select.mode
    attributes:
      options:
        - scroll
        - static
""",
            "unknown",
            ["scroll", "static"],
            id="no_initial_option",
        ),
        pytest.param(
            """
---
entities:
  - name: Mode
    id: select.mode
    state: invalid
    attributes:
      options:
        - scroll
        - static
""",
            "unknown",
            ["scroll", "static"],
            id="initial_option_not_in_options",
        ),
    ],
)
async def test_select_initial_state(
    hass: HomeAssistant,
    setup_integration: None,
    expected_state: str,
    expected_options: list[str],
) -> None:
    """Test select entity initial state resolution."""
    state = hass.states.get("select.mode")
    assert state
    assert state.state == expected_state
    assert state.attributes["options"] == expected_options


@pytest.mark.parametrize(
    "config_yaml",
    [
        """
---
entities:
  - name: Mode
    id: select.mode
    state: static
"""
    ],
    ids=["no_options"],
)
async def test_select_without_options(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test select entity without options defaults to empty list."""
    state = hass.states.get("select.mode")
    assert state
    assert state.state == "unknown"
    assert state.attributes["options"] == []

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            SELECT_DOMAIN,
            SERVICE_SELECT_OPTION,
            service_data={ATTR_ENTITY_ID: "select.mode", ATTR_OPTION: "static"},
            blocking=True,
        )


@pytest.mark.parametrize(
    ("state", "attributes", "match"),
    [
        (None, {"options": "scroll"}, "Expected type 'list' for 'options'"),
        (None, {"options": [1, 2, 3]}, "Expected str for 'options'"),
        (None, {"options": [True, False]}, "Expected str for 'options'"),
        (None, {"current_option": 123}, "Expected type 'str'"),
        (123, {"options": ["123"]}, "Expected type 'str'"),
    ],
    ids=[
        "options_string",
        "options_ints",
        "options_bools",
        "current_option_int",
        "state_int",
    ],
)
def test_select_invalid_types(
    state: Any, attributes: dict[str, Any], match: str
) -> None:
    """Test invalid option or state types raise TypeError."""
    entity = ParsedEntity(
        platform=SELECT_DOMAIN,
        entity_id="select.mode",
        name="Mode",
        device_info=None,
        area_name=None,
        state=state,
        attributes=attributes,
    )
    with pytest.raises(TypeError, match=match):
        SyntheticHomeSelect(entity, state=entity.state, **entity.attributes)
