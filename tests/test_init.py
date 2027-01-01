"""Test Synthetic Home initialization."""

import pathlib
from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    floor_registry as fr,
    entity_registry as er,
)
from homeassistant.const import Platform
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

import custom_components.synthetic_home as synthetic_home
from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.const import DOMAIN
from custom_components.synthetic_home.model import ParsedHome

INVENTORY = """
---
areas:
- name: Backyard
  id: backyard
  floor: Ground
- name: Living Room
  id: living_room
  floor: Ground
- name: Loft
  id: loft
  floor: Upstairs
- name: Garage
  id: garage
  floor: Ground
- name: Basement
  id: basement
entities:
- name: Garage Door
  id: light.garage_door
  area: garage
  state: false
  attributes:
    supported_color_modes:
    - onoff
    color_mode:
    - onoff
"""


@pytest.mark.parametrize(("config_yaml"), [INVENTORY], ids=["yaml"])
async def test_areas(
    hass: HomeAssistant, setup_integration: None, area_registry: ar.AreaRegistry
) -> None:
    """Test that areas are created as defined in the inventory."""

    area_entries = area_registry.async_list_areas()
    assert {entry.name for entry in area_entries} == {
        "Backyard",
        "Living Room",
        "Loft",
        "Basement",
        "Garage",
    }


@pytest.mark.parametrize(("config_yaml"), [INVENTORY], ids=["yaml"])
async def test_floors(
    hass: HomeAssistant, setup_integration: None, floor_registry: fr.FloorRegistry
) -> None:
    """Test that floors are created as defined in the inventory."""

    floor_entries = floor_registry.async_list_floors()
    assert {entry.name for entry in floor_entries} == {"Ground", "Upstairs"}


@pytest.mark.parametrize(("config_yaml"), [INVENTORY], ids=["yaml"])
async def test_reload_with_existing_floors(
    hass: HomeAssistant,
    setup_integration: None,
    config_entry: MockConfigEntry,
    floor_registry: fr.FloorRegistry,
) -> None:
    """Test reloading the integration does not fail when floors already exist."""

    assert await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()

    floor_entries = floor_registry.async_list_floors()
    assert {entry.name for entry in floor_entries} == {"Ground", "Upstairs"}


@pytest.mark.parametrize(("config_yaml"), [INVENTORY], ids=["yaml"])
@pytest.mark.parametrize(("platforms"), [[Platform.LIGHT]])
async def test_entities(
    hass: HomeAssistant,
    setup_integration: None,
    entity_registry: er.EntityRegistry,
    area_registry: ar.AreaRegistry,
) -> None:
    """Test that areas for entities without devices are assigned properly."""

    area_entry = area_registry.async_get_or_create("Garage")
    entity_entries = er.async_entries_for_area(entity_registry, area_entry.id)
    assert {entry.entity_id for entry in entity_entries} == {"light.garage_door"}


def test_all_platforms_registered() -> None:
    """Test that all platform modules in synthetic_home are registered in PLATFORMS."""
    package_dir = pathlib.Path(synthetic_home.__file__).parent
    known_platforms = {platform.value for platform in Platform}
    platform_modules = {
        Platform(path.stem)
        for path in package_dir.glob("*.py")
        if path.stem in known_platforms
    }
    assert set(PLATFORMS) == platform_modules


@pytest.mark.parametrize(
    "config_yaml",
    [
        """
---
entities:
  - name: Alarm
    id: alarm_control_panel.alarm
    state: disarmed
  - name: Phone
    id: notify.phone
"""
    ],
    ids=["yaml"],
)
async def test_setup_forwards_alarm_and_notify_platforms(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
) -> None:
    """Test that setup forwards alarm_control_panel and notify using real PLATFORMS."""
    config_entry.add_to_hass(hass)
    assert await async_setup_component(hass, "homeassistant", {})
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    alarm_state = hass.states.get("alarm_control_panel.alarm")
    assert alarm_state is not None
    assert alarm_state.state == "disarmed"

    notify_state = hass.states.get("notify.phone")
    assert notify_state is not None
    assert notify_state.state == "unknown"

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.parametrize(("config_yaml"), [INVENTORY], ids=["yaml"])
async def test_runtime_data(
    hass: HomeAssistant,
    setup_integration: None,
    config_entry: MockConfigEntry,
) -> None:
    """Test that parsed home data is stored on entry.runtime_data, not hass.data."""
    assert isinstance(config_entry.runtime_data, ParsedHome)
    assert set(config_entry.runtime_data.floors) == {"Ground", "Upstairs"}
    assert DOMAIN not in hass.data


async def test_unload_entry_without_setup_data(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
) -> None:
    """Test unloading succeeds when async_setup_entry was mocked and set no data."""
    config_entry.add_to_hass(hass)
    with patch(
        "custom_components.synthetic_home.async_setup_entry",
        return_value=True,
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()
