"""Test Synthetic Home camera."""

import pytest

from homeassistant.components.camera import (
    DOMAIN as CAMERA_DOMAIN,
    SERVICE_DISABLE_MOTION,
    SERVICE_ENABLE_MOTION,
    CameraEntityFeature,
    CameraState,
)
from homeassistant.components.camera.const import DATA_COMPONENT
from homeassistant.const import (
    ATTR_ENTITY_ID,
    Platform,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
)
from homeassistant.core import HomeAssistant

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up camera platform."""
    return [Platform.CAMERA]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/camera-example.yaml", "camera.outdoor_camera")],
)
async def test_camera(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test camera entity from fixture."""
    state = hass.states.get(test_entity)
    assert state
    assert state.state == CameraState.IDLE
    assert state.attributes["friendly_name"] == "Outdoor Camera"
    assert (
        state.attributes["supported_features"]
        == CameraEntityFeature.ON_OFF | CameraEntityFeature.STREAM
    )
    assert isinstance(state.attributes["access_token"], str)
    assert (
        state.attributes["entity_picture"]
        == f"/api/camera_proxy/{test_entity}?token={state.attributes['access_token']}"
    )
    assert "motion_detection" not in state.attributes

    camera = hass.data[DATA_COMPONENT].get_entity(test_entity)
    assert camera is not None
    assert camera.is_on is True
    assert camera.is_recording is False
    assert camera.is_streaming is False
    assert camera.motion_detection_enabled is False
    assert await camera.async_camera_image() is None

    await hass.services.async_call(
        CAMERA_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    assert camera.is_on is False

    await hass.services.async_call(
        CAMERA_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    assert camera.is_on is True

    await hass.services.async_call(
        CAMERA_DOMAIN,
        SERVICE_ENABLE_MOTION,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.attributes["motion_detection"] is True

    await hass.services.async_call(
        CAMERA_DOMAIN,
        SERVICE_DISABLE_MOTION,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert "motion_detection" not in state.attributes


@pytest.mark.parametrize(
    ("config_yaml", "expected_state", "expected_recording", "expected_streaming"),
    [
        (
            f"entities:\n  - name: Front Camera\n    id: camera.front_camera\n    state: {raw_state}\n",
            expected_state,
            expected_recording,
            expected_streaming,
        )
        for raw_state, expected_state, expected_recording, expected_streaming in (
            ("idle", CameraState.IDLE, False, False),
            ("recording", CameraState.RECORDING, True, False),
            ("streaming", CameraState.STREAMING, False, True),
        )
    ],
)
async def test_camera_states(
    hass: HomeAssistant,
    setup_integration: None,
    expected_state: CameraState,
    expected_recording: bool,
    expected_streaming: bool,
) -> None:
    """Test camera initialization from state values and turn_off reset."""
    entity_id = "camera.front_camera"
    state = hass.states.get(entity_id)
    assert state
    assert state.state == expected_state

    camera = hass.data[DATA_COMPONENT].get_entity(entity_id)
    assert camera is not None
    assert camera.is_recording is expected_recording
    assert camera.is_streaming is expected_streaming

    await hass.services.async_call(
        CAMERA_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )
    state = hass.states.get(entity_id)
    assert state
    assert state.state == CameraState.IDLE
    assert camera.is_on is False
    assert camera.is_recording is False
    assert camera.is_streaming is False


@pytest.mark.parametrize(
    "config_yaml",
    [
        """
entities:
  - name: Driveway Camera
    id: camera.driveway_camera
    state: idle
    attributes:
      is_on: false
      is_recording: true
      is_streaming: true
      motion_detection_enabled: true
      supported_features:
        - camera.CameraEntityFeature.ON_OFF
"""
    ],
)
async def test_camera_attribute_overrides(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test explicit attributes override state defaults."""
    entity_id = "camera.driveway_camera"
    state = hass.states.get(entity_id)
    assert state
    assert state.state == CameraState.RECORDING
    assert state.attributes["supported_features"] == CameraEntityFeature.ON_OFF
    assert state.attributes["motion_detection"] is True

    camera = hass.data[DATA_COMPONENT].get_entity(entity_id)
    assert camera is not None
    assert camera.is_on is False
    assert camera.is_recording is True
    assert camera.is_streaming is True
    assert camera.motion_detection_enabled is True
