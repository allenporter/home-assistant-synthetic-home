"""Test Synthetic Home vacuum."""

import inspect

import pytest


from homeassistant.const import Platform
from homeassistant.components.vacuum import (
    DOMAIN as VACUUM_DOMAIN,
    SERVICE_CLEAN_AREA,
    SERVICE_START,
    SERVICE_PAUSE,
    SERVICE_STOP,
    SERVICE_RETURN_TO_BASE,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.vacuum import (
    SUPPORTED_ATTRIBUTES,
    SyntheticVacuum,
)

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.VACUUM]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/vacuum-example.yaml", "vacuum.robot_vacuum")],
)
async def test_vacuum(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test robot vacuum."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "docked"
    assert state.attributes == {
        "friendly_name": "Robot Vacuum",
        "supported_features": 12316,
    }

    await hass.services.async_call(
        VACUUM_DOMAIN,
        SERVICE_START,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "cleaning"

    await hass.services.async_call(
        VACUUM_DOMAIN,
        SERVICE_PAUSE,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "paused"

    await hass.services.async_call(
        VACUUM_DOMAIN,
        SERVICE_STOP,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "idle"

    await hass.services.async_call(
        VACUUM_DOMAIN,
        SERVICE_RETURN_TO_BASE,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "returning"


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Legacy Battery Vacuum
    id: vacuum.legacy_battery_vacuum
    state: docked
    attributes:
      supported_features:
        - vacuum.VacuumEntityFeature.START
        - vacuum.VacuumEntityFeature.STATE
      battery_level: 85
      battery_icon: mdi:battery-80
"""
    ],
)
async def test_vacuum_ignores_legacy_battery_attributes(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test legacy battery attributes are removed from __init__ and ignored in YAML."""
    init_params = inspect.signature(SyntheticVacuum.__init__).parameters
    assert "battery_level" not in SUPPORTED_ATTRIBUTES
    assert "battery_icon" not in SUPPORTED_ATTRIBUTES
    assert "battery_level" not in init_params
    assert "battery_icon" not in init_params

    state = hass.states.get("vacuum.legacy_battery_vacuum")
    assert state
    assert state.state == "docked"
    assert state.attributes == {
        "friendly_name": "Legacy Battery Vacuum",
        "supported_features": 12288,
    }


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Room Vacuum
    id: vacuum.room_vacuum
    state: docked
    attributes:
      supported_features:
        - vacuum.VacuumEntityFeature.START
        - vacuum.VacuumEntityFeature.STOP
        - vacuum.VacuumEntityFeature.STATE
        - vacuum.VacuumEntityFeature.CLEAN_AREA
      segments:
        - id: kitchen
          name: Kitchen
        - id: bedroom_1
          name: Master bedroom
          group: Bedrooms
  - name: Unconfigured Segments Vacuum
    id: vacuum.unconfigured_segments_vacuum
    state: docked
    attributes:
      supported_features:
        - vacuum.VacuumEntityFeature.STATE
        - vacuum.VacuumEntityFeature.CLEAN_AREA
"""
    ],
)
async def test_vacuum_clean_area_and_segments(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test vacuum segments retrieval and clean_area service."""
    entity_id = "vacuum.room_vacuum"
    ws_client = await hass_ws_client(hass)
    await ws_client.send_json_auto_id(
        {"type": "vacuum/get_segments", "entity_id": entity_id}
    )
    msg = await ws_client.receive_json()
    assert msg["success"], msg
    assert msg["result"] == {
        "segments": [
            {"id": "kitchen", "name": "Kitchen", "group": None},
            {"id": "bedroom_1", "name": "Master bedroom", "group": "Bedrooms"},
        ]
    }

    await ws_client.send_json_auto_id(
        {
            "type": "vacuum/get_segments",
            "entity_id": "vacuum.unconfigured_segments_vacuum",
        }
    )
    empty_msg = await ws_client.receive_json()
    assert empty_msg["success"], empty_msg
    assert empty_msg["result"] == {"segments": []}

    entity_registry = er.async_get(hass)
    entity_registry.async_update_entity_options(
        entity_id,
        VACUUM_DOMAIN,
        {"area_mapping": {"kitchen_area": ["kitchen"]}},
    )

    state = hass.states.get(entity_id)
    assert state
    assert state.state == "docked"

    await hass.services.async_call(
        VACUUM_DOMAIN,
        SERVICE_CLEAN_AREA,
        service_data={ATTR_ENTITY_ID: entity_id, "cleaning_area_id": ["kitchen_area"]},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state
    assert state.state == "cleaning"


@pytest.mark.parametrize(
    "config_yaml",
    [
        "entities: [{name: Vacuum, id: vacuum.test}]",
        "entities: [{name: Vacuum, id: vacuum.test, state: unknown}]",
        "entities: [{name: Vacuum, id: vacuum.test, state: unavailable}]",
    ],
    ids=["omitted", "state_unknown", "state_unavailable"],
)
async def test_vacuum_initial_unknown_states(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test omitted, unknown, and unavailable states leave vacuum activity unknown."""
    state = hass.states.get("vacuum.test")
    assert state
    assert state.state == "unknown"


@pytest.mark.parametrize("raw_state", ["invalid", ""], ids=["invalid", "empty"])
def test_vacuum_invalid_state(raw_state: str) -> None:
    """Test invalid vacuum state raises ValueError."""
    entity = ParsedEntity(
        platform=VACUUM_DOMAIN,
        entity_id="vacuum.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=raw_state,
        attributes={},
    )
    with pytest.raises(ValueError):
        SyntheticVacuum(entity, state=entity.state)
