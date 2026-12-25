"""Test Synthetic Home device_tracker."""

from unittest.mock import patch

import pytest

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from pytest_homeassistant.common import MockConfigEntry

from custom_components.synthetic_home import PLATFORMS

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.DEVICE_TRACKER]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/mobile-phone-example.yaml", "device_tracker.android")],
)
async def test_device_tracker(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test a device tracker entity."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "home"
    assert state.attributes["friendly_name"] == "Android"
    assert state.attributes["source_type"] == "gps"
    assert state.attributes["in_zones"] == []


@pytest.mark.parametrize(
    "config_yaml_fixture", [f"{FIXTURES}/mobile-phone-zone-example.yaml"]
)
async def test_device_tracker_in_zone(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    config_yaml_fixture: str,
) -> None:
    """Test a device tracker in a zone using in_zones and GPS coordinates."""
    assert await async_setup_component(
        hass,
        "zone",
        {
            "zone": [
                {
                    "name": "Work",
                    "latitude": 37.7749,
                    "longitude": -122.4194,
                    "radius": 100,
                }
            ]
        },
    )
    config_entry.add_to_hass(hass)
    with patch("custom_components.synthetic_home.PLATFORMS", [Platform.DEVICE_TRACKER]):
        assert await async_setup_component(hass, "homeassistant", {})
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("device_tracker.phone_in_zone")
    assert state
    assert state.state == "Work"
    assert state.attributes["in_zones"] == ["zone.work"]

    state = hass.states.get("device_tracker.gps_phone")
    assert state
    assert state.state == "Work"
    assert state.attributes["in_zones"] == ["zone.work"]
    assert state.attributes["latitude"] == 37.7749
    assert state.attributes["longitude"] == -122.4194


def test_device_tracker_platform_registered() -> None:
    """Test that the device_tracker platform is loaded by the integration."""
    assert Platform.DEVICE_TRACKER in PLATFORMS
