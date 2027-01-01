"""Camera platform for Synthetic Home."""

from synthetic_home.common import StateValue

from homeassistant.components.camera import (
    DOMAIN as CAMERA_DOMAIN,
    Camera,
    CameraEntityFeature,
    CameraState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "supported_features",
    "is_on",
    "is_recording",
    "is_streaming",
    "motion_detection_enabled",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up camera platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeCamera(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == CAMERA_DOMAIN
    )


class SyntheticHomeCamera(SyntheticEntity, Camera):
    """synthetic_home camera class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        supported_features: CameraEntityFeature | None = None,
        is_on: bool | None = None,
        is_recording: bool | None = None,
        is_streaming: bool | None = None,
        motion_detection_enabled: bool | None = None,
    ) -> None:
        """Initialize SyntheticHomeCamera."""
        super().__init__(entity)
        # SyntheticEntity.__init__ does not call super().__init__().
        Camera.__init__(self)
        if supported_features is not None:
            self._attr_supported_features = CameraEntityFeature(0) | supported_features
        if state is not None:
            self._attr_is_recording = state == CameraState.RECORDING
            self._attr_is_streaming = state == CameraState.STREAMING
        if is_on is not None:
            self._attr_is_on = is_on
        if is_recording is not None:
            self._attr_is_recording = is_recording
        if is_streaming is not None:
            self._attr_is_streaming = is_streaming
        if motion_detection_enabled is not None:
            self._attr_motion_detection_enabled = motion_detection_enabled

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return bytes of camera image."""
        return None

    async def async_turn_on(self) -> None:
        """Turn on camera."""
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self) -> None:
        """Turn off camera."""
        self._attr_is_on = False
        # Camera.state derives from is_recording/is_streaming and ignores is_on.
        self._attr_is_recording = False
        self._attr_is_streaming = False
        self.async_write_ha_state()

    async def async_enable_motion_detection(self) -> None:
        """Enable motion detection in the camera."""
        self._attr_motion_detection_enabled = True
        self.async_write_ha_state()

    async def async_disable_motion_detection(self) -> None:
        """Disable motion detection in the camera."""
        self._attr_motion_detection_enabled = False
        self.async_write_ha_state()
