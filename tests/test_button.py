"""Test Synthetic Home button."""

import pytest

from homeassistant.components.button import (
    DOMAIN as BUTTON_DOMAIN,
    SERVICE_PRESS,
    ButtonDeviceClass,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up button platform."""
    return [Platform.BUTTON]


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Doorbell
    id: button.doorbell
"""
    ],
)
async def test_button_press(hass: HomeAssistant, setup_integration: None) -> None:
    """Test pressing a button entity updates its timestamp state."""
    state = hass.states.get("button.doorbell")
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Doorbell",
    }

    await hass.services.async_call(
        BUTTON_DOMAIN,
        SERVICE_PRESS,
        service_data={ATTR_ENTITY_ID: "button.doorbell"},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get("button.doorbell")
    assert state
    assert state.state != "unknown"
    assert dt_util.parse_datetime(state.state) is not None


@pytest.mark.parametrize(
    ("config_yaml", "expected_device_class"),
    [
        (
            """---
entities:
  - name: Restart Router
    id: button.restart_router
    attributes:
      device_class: restart
""",
            ButtonDeviceClass.RESTART,
        ),
        (
            """---
entities:
  - name: Identify Light
    id: button.identify_light
    attributes:
      device_class: button.ButtonDeviceClass.IDENTIFY
""",
            ButtonDeviceClass.IDENTIFY,
        ),
    ],
    ids=["string_device_class", "enum_device_class"],
)
async def test_button_device_class(
    hass: HomeAssistant,
    setup_integration: None,
    expected_device_class: ButtonDeviceClass,
) -> None:
    """Test button entity supports device_class via string or enum."""
    states = hass.states.async_all(BUTTON_DOMAIN)
    assert len(states) == 1
    state = states[0]
    assert state.state == "unknown"
    assert state.attributes["device_class"] == expected_device_class
