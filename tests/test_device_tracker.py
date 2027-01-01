"""Test Synthetic Home device_tracker."""

import textwrap
from typing import Any

import pytest
import yaml

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.synthetic_home import PLATFORMS

from .conftest import FIXTURES

WORK_GPS = {"latitude": 37.7749, "longitude": -122.4194}

PHONE_YAML_TEMPLATE = """---
devices:
  - name: Phone
    id: phone
entities:
  - name: Phone
    id: device_tracker.phone
    device: phone
{extra}
"""


def _phone_yaml(**fields: Any) -> str:
    """Build a single device_tracker YAML config snippet."""
    extra = textwrap.indent(yaml.safe_dump(fields), "    ")
    return PHONE_YAML_TEMPLATE.format(extra=extra)


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.DEVICE_TRACKER]


@pytest.fixture(name="work_zone")
async def setup_work_zone(hass: HomeAssistant) -> None:
    """Configure a Work zone for tracker tests."""
    assert await async_setup_component(
        hass,
        "zone",
        {"zone": [{"name": "Work", **WORK_GPS, "radius": 100}]},
    )


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/mobile-phone-example.yaml", "device_tracker.android")],
)
async def test_device_tracker(
    hass: HomeAssistant,
    setup_integration: None,
    test_entity: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test a device tracker entity."""
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "home"
    assert state.attributes["friendly_name"] == "Android"
    assert state.attributes["source_type"] == "gps"
    assert state.attributes["in_zones"] == ["zone.home"]
    assert "location_name" not in caplog.text


@pytest.mark.parametrize(
    ("config_yaml", "expected_state", "expected_in_zones"),
    [
        pytest.param(_phone_yaml(state="not_home"), "not_home", [], id="not_home"),
        pytest.param(
            _phone_yaml(state="NOT_HOME"), "not_home", [], id="not_home_uppercase"
        ),
        pytest.param(_phone_yaml(state="Work"), "Work", ["zone.work"], id="zone_name"),
        pytest.param(
            _phone_yaml(state="zone.work"), "Work", ["zone.work"], id="zone_entity_id"
        ),
        pytest.param(
            _phone_yaml(state="  zone.Work  "),
            "Work",
            ["zone.work"],
            id="zone_entity_id_whitespace_case",
        ),
        pytest.param(
            _phone_yaml(attributes={"location_name": "home"}),
            "home",
            ["zone.home"],
            id="location_name_home",
        ),
        pytest.param(
            _phone_yaml(state="not_home", attributes={"location_name": "Work"}),
            "Work",
            ["zone.work"],
            id="location_name_overrides_state",
        ),
        pytest.param(
            _phone_yaml(
                state="home",
                attributes={"location_name": "home", "in_zones": ["zone.work"]},
            ),
            "Work",
            ["zone.work"],
            id="in_zones_overrides_state_and_location",
        ),
        pytest.param(
            _phone_yaml(state="home", attributes={"in_zones": []}),
            "not_home",
            [],
            id="empty_in_zones_overrides_state",
        ),
        pytest.param(
            _phone_yaml(state="unknown_zone"), "not_home", [], id="unknown_zone"
        ),
        pytest.param(
            _phone_yaml(state="   ", attributes=WORK_GPS),
            "Work",
            ["zone.work"],
            id="blank_state_falls_back_to_gps",
        ),
        pytest.param(
            _phone_yaml(state="zone.", attributes=WORK_GPS),
            "Work",
            ["zone.work"],
            id="bare_zone_prefix_falls_back_to_gps",
        ),
        pytest.param(
            _phone_yaml(attributes={"location_name": 123, **WORK_GPS}),
            "Work",
            ["zone.work"],
            id="non_string_location_name_falls_back_to_gps",
        ),
        pytest.param(
            _phone_yaml(state="home", attributes=WORK_GPS),
            "home",
            ["zone.home"],
            id="state_home_overrides_gps",
        ),
    ],
)
async def test_device_tracker_location_mapped_to_in_zones(
    hass: HomeAssistant,
    work_zone: None,
    setup_integration: None,
    caplog: pytest.LogCaptureFixture,
    expected_state: str,
    expected_in_zones: list[str],
) -> None:
    """Test legacy state and location_name inputs map to in_zones without warnings."""
    state = hass.states.get("device_tracker.phone")
    assert state
    assert state.state == expected_state
    assert state.attributes["in_zones"] == expected_in_zones
    assert "location_name" not in caplog.text


@pytest.mark.parametrize(
    "config_yaml_fixture", [f"{FIXTURES}/mobile-phone-zone-example.yaml"]
)
async def test_device_tracker_in_zone(
    hass: HomeAssistant,
    work_zone: None,
    setup_integration: None,
) -> None:
    """Test a device tracker in a zone using in_zones and GPS coordinates."""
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
