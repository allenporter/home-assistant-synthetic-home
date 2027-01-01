"""Test Synthetic Home media player."""

import pytest


from homeassistant.const import Platform
from homeassistant.components.media_player import (
    DOMAIN as MEDIA_PLAYER_DOMAIN,
    SERVICE_MEDIA_STOP,
    SERVICE_TURN_ON,
    SERVICE_TURN_OFF,
    SERVICE_VOLUME_SET,
    SERVICE_MEDIA_PAUSE,
    SERVICE_MEDIA_NEXT_TRACK,
    SERVICE_MEDIA_PREVIOUS_TRACK,
    ATTR_MEDIA_VOLUME_LEVEL,
    SERVICE_MEDIA_PLAY,
    SERVICE_PLAY_MEDIA,
    ATTR_MEDIA_CONTENT_TYPE,
    ATTR_MEDIA_CONTENT_ID,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant

from custom_components.synthetic_home.media_player import SyntheticMediaPlayer
from custom_components.synthetic_home.model import ParsedEntity

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.MEDIA_PLAYER]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/smart-speaker-example.yaml", "media_player.smart_speaker")],
)
async def test_smart_speaker(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test smart speaker as a media player."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "playing"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "volume_level": 0.5,
        "supported_features": 22461,
        "media_track": 0,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "idle"

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_PLAY,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state
    assert state.state == "playing"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "volume_level": 0.5,
        "supported_features": 22461,
        "media_track": 0,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_VOLUME_SET,
        service_data={ATTR_ENTITY_ID: test_entity, ATTR_MEDIA_VOLUME_LEVEL: 0.6},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "playing"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "volume_level": 0.6,
        "supported_features": 22461,
        "media_track": 0,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_NEXT_TRACK,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "playing"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "volume_level": 0.6,
        "supported_features": 22461,
        "media_track": 1,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_PREVIOUS_TRACK,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "playing"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "volume_level": 0.6,
        "supported_features": 22461,
        "media_track": 0,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_STOP,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "idle"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "supported_features": 22461,
        "volume_level": 0.6,
        "media_track": 0,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "supported_features": 22461,
    }


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/smart-speaker-example.yaml", "media_player.smart_speaker")],
)
async def test_smart_speaker_play_media(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test smart speaker playing media."""

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_STOP,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "idle"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "supported_features": 22461,
        "volume_level": 0.5,
        "media_track": 0,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_PLAY_MEDIA,
        service_data={
            ATTR_ENTITY_ID: test_entity,
            ATTR_MEDIA_CONTENT_TYPE: "audio",
            ATTR_MEDIA_CONTENT_ID: "media-source://foo",
        },
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "playing"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "volume_level": 0.5,
        "supported_features": 22461,
        "media_track": 0,
    }


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/smart-speaker-example.yaml", "media_player.smart_speaker")],
)
async def test_pause_media_player(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test smart speaker as a media player."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "playing"
    assert state.attributes == {
        "friendly_name": "Smart Speaker",
        "device_class": "speaker",
        "volume_level": 0.5,
        "supported_features": 22461,
        "media_track": 0,
    }

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_PAUSE,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "paused"


@pytest.mark.parametrize(
    "config_yaml",
    [
        "entities: [{name: Speaker, id: media_player.test}]",
        "entities: [{name: Speaker, id: media_player.test, state: unknown}]",
        "entities: [{name: Speaker, id: media_player.test, state: unavailable}]",
    ],
    ids=["omitted", "state_unknown", "state_unavailable"],
)
async def test_media_player_initial_unknown_states(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test omitted, unknown, and unavailable states stay unknown without media_track."""
    state = hass.states.get("media_player.test")
    assert state
    assert state.state == "unknown"
    assert "media_track" not in state.attributes


@pytest.mark.parametrize("raw_state", ["invalid", ""], ids=["invalid", "empty"])
def test_media_player_invalid_state(raw_state: str) -> None:
    """Test invalid media player state raises ValueError."""
    entity = ParsedEntity(
        platform=MEDIA_PLAYER_DOMAIN,
        entity_id="media_player.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=raw_state,
        attributes={},
    )
    with pytest.raises(ValueError):
        SyntheticMediaPlayer(entity, state=entity.state)
