"""Test Synthetic Home scene."""

from typing import Any
from unittest.mock import patch

import pytest

from homeassistant.components.scene import (
    ATTR_TRANSITION,
    DOMAIN as SCENE_DOMAIN,
    SERVICE_TURN_ON,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import area_registry as ar, entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, mock_restore_cache


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up scene platform."""
    return [Platform.SCENE]


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Movie Time
    id: scene.movie_time
"""
    ],
)
@pytest.mark.parametrize(
    "extra_service_data",
    [{}, {ATTR_TRANSITION: 2.5}],
    ids=["default", "with_transition"],
)
async def test_scene_activate(
    hass: HomeAssistant,
    setup_integration: None,
    extra_service_data: dict[str, Any],
) -> None:
    """Test activating a scene entity updates its timestamp state."""
    state = hass.states.get("scene.movie_time")
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Movie Time",
    }

    await hass.services.async_call(
        SCENE_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: "scene.movie_time", **extra_service_data},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get("scene.movie_time")
    assert state
    assert state.state != "unknown"
    assert dt_util.parse_datetime(state.state) is not None


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
areas:
  - name: Living Room
    id: living_room
entities:
  - name: Movie Time
    id: scene.movie_time
    area: living_room
"""
    ],
)
async def test_scene_restore_state_and_area(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    platforms: list[Platform],
    area_registry: ar.AreaRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test scene restores prior activation timestamp and preserves area assignment."""
    restored_ts = "2026-01-01T12:00:00+00:00"
    mock_restore_cache(hass, [State("scene.movie_time", restored_ts)])

    config_entry.add_to_hass(hass)
    with patch("custom_components.synthetic_home.PLATFORMS", platforms):
        assert await async_setup_component(hass, "homeassistant", {})
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("scene.movie_time")
    assert state
    assert state.state == restored_ts

    area_entry = area_registry.async_get_area_by_name("Living Room")
    assert area_entry is not None
    entity_entry = entity_registry.async_get("scene.movie_time")
    assert entity_entry is not None
    assert entity_entry.area_id == area_entry.id
