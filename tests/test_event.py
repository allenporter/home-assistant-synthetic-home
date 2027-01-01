"""Test Synthetic Home event platform."""

from typing import Any
from unittest.mock import patch

import pytest

from homeassistant.components.event import (
    DATA_COMPONENT,
    EventDeviceClass,
    EventExtraStoredData,
)
from homeassistant.const import STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant, State
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import (
    MockConfigEntry,
    mock_restore_cache_with_extra_data,
)

from custom_components.synthetic_home import PLATFORMS
from custom_components.synthetic_home.event import SyntheticHomeEventEntity
from custom_components.synthetic_home.model import ParsedEntity

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up event platform."""
    return [Platform.EVENT]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/washer-example.yaml", "event.lg_washer")],
)
async def test_event_initial_state_and_trigger(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test event entity starts unknown and records triggered synthetic events."""
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Lg Washer",
        "event_types": ["started", "finished", "error"],
        "event_type": None,
    }

    entity = hass.data[DATA_COMPONENT].get_entity(test_entity)
    assert isinstance(entity, SyntheticHomeEventEntity)

    entity.trigger_event("started", {"cycle": "normal"})
    await hass.async_block_till_done()
    first_state = hass.states.get(test_entity)
    assert first_state
    first_ts = dt_util.parse_datetime(first_state.state)
    assert first_ts is not None
    assert first_state.attributes == {
        "friendly_name": "Lg Washer",
        "event_types": ["started", "finished", "error"],
        "event_type": "started",
        "cycle": "normal",
    }

    entity.trigger_event("finished")
    await hass.async_block_till_done()
    second_state = hass.states.get(test_entity)
    assert second_state
    second_ts = dt_util.parse_datetime(second_state.state)
    assert second_ts is not None
    assert second_ts > first_ts
    assert second_state.attributes == {
        "friendly_name": "Lg Washer",
        "event_types": ["started", "finished", "error"],
        "event_type": "finished",
    }


@pytest.mark.parametrize("config_yaml_fixture", [f"{FIXTURES}/washer-example.yaml"])
async def test_event_invalid_type_raises(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test triggering an undeclared event type raises ValueError without changing state."""
    entity = hass.data[DATA_COMPONENT].get_entity("event.lg_washer")
    assert isinstance(entity, SyntheticHomeEventEntity)

    with pytest.raises(ValueError, match="Invalid event type"):
        entity.trigger_event("unknown_event")

    state = hass.states.get("event.lg_washer")
    assert state
    assert state.state == "unknown"
    assert state.attributes["event_type"] is None


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Front Doorbell
    id: event.front_doorbell
    attributes:
      device_class: event.EventDeviceClass.DOORBELL
      event_types:
        - ring
      event_type: ring
"""
    ],
)
async def test_event_device_class_and_initial_event(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test event entity supports device_class and an initial event_type."""
    state = hass.states.get("event.front_doorbell")
    assert state
    assert dt_util.parse_datetime(state.state) is not None
    assert state.attributes == {
        "friendly_name": "Front Doorbell",
        "device_class": EventDeviceClass.DOORBELL,
        "event_types": ["ring"],
        "event_type": "ring",
    }


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Bare Event
    id: event.bare_event
"""
    ],
)
async def test_event_without_event_types(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test event entity defaults event_types to an empty list when omitted."""
    state = hass.states.get("event.bare_event")
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Bare Event",
        "event_types": [],
        "event_type": None,
    }


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Front Doorbell
    id: event.front_doorbell
    attributes:
      device_class: event.EventDeviceClass.DOORBELL
      event_types:
        - ring
      event_type: ring
"""
    ],
)
async def test_event_initial_event_survives_unknown_restore_state(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    platforms: list[Platform],
) -> None:
    """Test initial event_type is seeded when restore state is unknown."""
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State("event.front_doorbell", STATE_UNKNOWN),
                EventExtraStoredData(None, None).as_dict(),
            )
        ],
    )
    config_entry.add_to_hass(hass)
    with patch("custom_components.synthetic_home.PLATFORMS", platforms):
        assert await async_setup_component(hass, "homeassistant", {})
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("event.front_doorbell")
    assert state
    assert dt_util.parse_datetime(state.state) is not None
    assert state.attributes["event_type"] == "ring"


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Front Doorbell
    id: event.front_doorbell
    attributes:
      device_class: event.EventDeviceClass.DOORBELL
      event_types:
        - ring
        - ding
      event_type: ring
"""
    ],
)
async def test_event_restored_event_preserved_over_initial(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    platforms: list[Platform],
) -> None:
    """Test a restored runtime event is preserved instead of overwritten by initial event_type."""
    restored_ts = "2026-01-01T12:00:00.000+00:00"
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State("event.front_doorbell", restored_ts),
                EventExtraStoredData("ding", {"button": 1}).as_dict(),
            )
        ],
    )
    config_entry.add_to_hass(hass)
    with patch("custom_components.synthetic_home.PLATFORMS", platforms):
        assert await async_setup_component(hass, "homeassistant", {})
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("event.front_doorbell")
    assert state
    assert state.state == restored_ts
    assert state.attributes["event_type"] == "ding"
    assert state.attributes["button"] == 1


def test_event_invalid_event_types_and_initial_event() -> None:
    """Test malformed event_types and invalid initial event_type fail loudly."""
    entity = ParsedEntity(
        platform="event",
        entity_id="event.doorbell",
        name="Doorbell",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )
    invalid_event_types: Any = "ring"
    with pytest.raises(TypeError, match="Expected type 'list' for 'event_types'"):
        SyntheticHomeEventEntity(entity, event_types=invalid_event_types)

    with pytest.raises(ValueError, match="Invalid event type"):
        SyntheticHomeEventEntity(entity, event_types=["ring"], event_type="bogus")


def test_event_platform_registered() -> None:
    """Test that the event platform is loaded by the integration."""
    assert Platform.EVENT in PLATFORMS
