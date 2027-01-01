"""Remote platform for Synthetic Home."""

from collections.abc import Iterable
from typing import Any

from homeassistant.components.remote import (
    ATTR_ACTIVITY,
    DOMAIN as REMOTE_DOMAIN,
    RemoteEntity,
    RemoteEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from synthetic_home.common import StateValue

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "is_on",
    "current_activity",
    "activity_list",
    "supported_features",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up remote platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeRemote(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == REMOTE_DOMAIN
    )


class SyntheticHomeRemote(SyntheticEntity, RemoteEntity):
    """synthetic_home remote class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        is_on: bool | None = None,
        current_activity: str | None = None,
        activity_list: list[str] | None = None,
        supported_features: RemoteEntityFeature | int | None = None,
    ) -> None:
        """Initialize SyntheticHomeRemote."""
        super().__init__(entity)
        if supported_features is not None:
            self._attr_supported_features = RemoteEntityFeature(0) | supported_features
        if state is not None:
            # PyYAML + mashumaro coerce unquoted on/off/true/false to "True"/"False".
            if isinstance(state, bool):
                self._attr_is_on = state
            elif state in (STATE_ON, "True"):
                self._attr_is_on = True
            elif state in (STATE_OFF, "False"):
                self._attr_is_on = False
        if is_on is not None:
            self._attr_is_on = is_on
        if current_activity is not None:
            self._attr_current_activity = current_activity
        if activity_list is not None:
            self._attr_activity_list = list(activity_list)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the remote on."""
        self._attr_is_on = True
        if (activity := kwargs.get(ATTR_ACTIVITY)) is not None:
            self._attr_current_activity = activity
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the remote off."""
        self._attr_is_on = False
        self._attr_current_activity = None
        self.async_write_ha_state()

    async def async_send_command(self, command: Iterable[str], **kwargs: Any) -> None:
        """Send commands to a device."""
        last_command: str | None = None
        for com in command:
            last_command = com
        if last_command is not None:
            self._attr_extra_state_attributes = {"last_command_sent": last_command}
        self.async_write_ha_state()
