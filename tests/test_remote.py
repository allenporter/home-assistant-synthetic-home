"""Test Synthetic Home remote platform."""

import pytest

from homeassistant.components.remote import (
    ATTR_ACTIVITY,
    ATTR_COMMAND,
    DOMAIN as REMOTE_DOMAIN,
    SERVICE_SEND_COMMAND,
    RemoteEntityFeature,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TOGGLE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    Platform,
)
from homeassistant.core import HomeAssistant

from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.remote import SyntheticHomeRemote

ACTIVITY_REMOTE_YAML = """---
entities:
  - name: Living Room Remote
    id: remote.living_room
    state: "on"
    attributes:
      supported_features:
        - remote.RemoteEntityFeature.ACTIVITY
        - remote.RemoteEntityFeature.LEARN_COMMAND
        - remote.RemoteEntityFeature.DELETE_COMMAND
      current_activity: Watch TV
      activity_list:
        - Watch TV
        - Play Game
        - Listen to Music
"""


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up remote platform."""
    return [Platform.REMOTE]


@pytest.mark.parametrize(
    "config_yaml",
    ["entities: [{name: Living Room Remote, id: remote.living_room}]"],
)
async def test_remote_defaults_and_toggle_services(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test default attributes and turn_on, turn_off, and toggle services."""
    entity_id = "remote.living_room"
    state = hass.states.get(entity_id)
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Living Room Remote",
        "supported_features": 0,
    }

    for service, expected_state in (
        (SERVICE_TURN_ON, "on"),
        (SERVICE_TURN_OFF, "off"),
        (SERVICE_TOGGLE, "on"),
    ):
        await hass.services.async_call(
            REMOTE_DOMAIN,
            service,
            service_data={ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
        state = hass.states.get(entity_id)
        assert state
        assert state.state == expected_state


@pytest.mark.parametrize("config_yaml", [ACTIVITY_REMOTE_YAML])
async def test_remote_activities_and_supported_features(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test activity attributes, supported features, and turn_on/turn_off updates."""
    entity_id = "remote.living_room"
    expected_features = (
        RemoteEntityFeature.ACTIVITY
        | RemoteEntityFeature.LEARN_COMMAND
        | RemoteEntityFeature.DELETE_COMMAND
    )
    state = hass.states.get(entity_id)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "friendly_name": "Living Room Remote",
        "supported_features": expected_features,
        "current_activity": "Watch TV",
        "activity_list": ["Watch TV", "Play Game", "Listen to Music"],
    }

    for service, data, expected_state, expected_activity in (
        (SERVICE_TURN_ON, {ATTR_ACTIVITY: "Play Game"}, "on", "Play Game"),
        (SERVICE_TURN_OFF, {}, "off", None),
        (SERVICE_TOGGLE, {ATTR_ACTIVITY: "Listen to Music"}, "on", "Listen to Music"),
    ):
        await hass.services.async_call(
            REMOTE_DOMAIN,
            service,
            service_data={ATTR_ENTITY_ID: entity_id, **data},
            blocking=True,
        )
        state = hass.states.get(entity_id)
        assert state
        assert state.state == expected_state
        assert state.attributes["current_activity"] == expected_activity


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Basic Remote
    id: remote.basic
    state: "off"
    attributes:
      current_activity: Watch TV
      activity_list:
        - Watch TV
"""
    ],
)
async def test_remote_activities_hidden_without_feature(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test activity attributes are omitted without RemoteEntityFeature.ACTIVITY."""
    state = hass.states.get("remote.basic")
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Basic Remote",
        "supported_features": 0,
    }


@pytest.mark.parametrize("config_yaml", [ACTIVITY_REMOTE_YAML])
async def test_remote_send_command(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test send_command records the last command alongside activity attributes."""
    entity_id = "remote.living_room"
    state = hass.states.get(entity_id)
    assert state
    assert "last_command_sent" not in state.attributes

    for command, expected_last in (
        ("Power", "Power"),
        (["VolumeUp", "Mute"], "Mute"),
        ([], "Mute"),
    ):
        await hass.services.async_call(
            REMOTE_DOMAIN,
            SERVICE_SEND_COMMAND,
            service_data={ATTR_ENTITY_ID: entity_id, ATTR_COMMAND: command},
            blocking=True,
        )
        state = hass.states.get(entity_id)
        assert state
        assert state.attributes["last_command_sent"] == expected_last
        assert state.attributes["current_activity"] == "Watch TV"
        assert state.attributes["activity_list"] == [
            "Watch TV",
            "Play Game",
            "Listen to Music",
        ]


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Quoted On
    id: remote.quoted_on
    state: "on"
  - name: Quoted Off
    id: remote.quoted_off
    state: "off"
  - name: Unquoted On
    id: remote.unquoted_on
    state: on
  - name: Unquoted True
    id: remote.unquoted_true
    state: true
  - name: Unquoted Off
    id: remote.unquoted_off
    state: off
  - name: Unquoted False
    id: remote.unquoted_false
    state: false
  - name: Unknown State
    id: remote.unknown_state
    state: unknown
  - name: Override On
    id: remote.override_on
    state: "off"
    attributes:
      is_on: true
  - name: Override Off
    id: remote.override_off
    state: "on"
    attributes:
      is_on: false
"""
    ],
)
async def test_remote_initial_state_parsing(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test YAML state coercion and is_on override precedence."""
    for entity_id, expected_state in (
        ("remote.quoted_on", "on"),
        ("remote.quoted_off", "off"),
        ("remote.unquoted_on", "on"),
        ("remote.unquoted_true", "on"),
        ("remote.unquoted_off", "off"),
        ("remote.unquoted_false", "off"),
        ("remote.unknown_state", "unknown"),
        ("remote.override_on", "on"),
        ("remote.override_off", "off"),
    ):
        state = hass.states.get(entity_id)
        assert state
        assert state.state == expected_state


@pytest.mark.parametrize("raw_state", [True, False])
def test_remote_bool_state_value(raw_state: bool) -> None:
    """Test direct ParsedEntity boolean state values are preserved."""
    entity = ParsedEntity(
        platform="remote",
        entity_id="remote.bool_state",
        name="Bool State",
        device_info=None,
        area_name=None,
        state=raw_state,
        attributes={},
    )
    assert SyntheticHomeRemote(entity, state=entity.state).is_on is raw_state
