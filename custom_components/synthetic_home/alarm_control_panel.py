"""Alarm control panel platform for Synthetic Home."""

import logging

from homeassistant.core import HomeAssistant
from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    DOMAIN as ALARM_CONTROL_PANEL_DOMAIN,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
    CodeFormat,
)
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from synthetic_home.common import StateValue

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = set(
    {
        "code_format",
        "supported_features",
    }
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up alarm_control_panel platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticHomeAlarmControlPanel(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == ALARM_CONTROL_PANEL_DOMAIN
    )


class SyntheticHomeAlarmControlPanel(SyntheticEntity, AlarmControlPanelEntity):
    """synthetic_home alarm control panel class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        *,
        code_format: CodeFormat | None = None,
        supported_features: AlarmControlPanelEntityFeature | None = None,
    ) -> None:
        """Initialize SyntheticHomeAlarmControlPanel."""
        super().__init__(entity)
        if state is not None and state not in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            self._attr_alarm_state = AlarmControlPanelState(state)
        if code_format is not None:
            self._attr_code_format = code_format
        if supported_features is not None:
            self._attr_supported_features = (
                AlarmControlPanelEntityFeature(0) | supported_features
            )
        self._attr_code_arm_required = False

    async def async_alarm_disarm(self, code: str | None = None) -> None:
        """Send disarm command."""
        self._attr_alarm_state = AlarmControlPanelState.DISARMED
        self.async_write_ha_state()

    async def async_alarm_arm_home(self, code: str | None = None) -> None:
        """Send arm home command."""
        self._attr_alarm_state = AlarmControlPanelState.ARMED_HOME
        self.async_write_ha_state()

    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        """Send arm away command."""
        self._attr_alarm_state = AlarmControlPanelState.ARMED_AWAY
        self.async_write_ha_state()

    async def async_alarm_arm_night(self, code: str | None = None) -> None:
        """Send arm night command."""
        self._attr_alarm_state = AlarmControlPanelState.ARMED_NIGHT
        self.async_write_ha_state()

    async def async_alarm_arm_vacation(self, code: str | None = None) -> None:
        """Send arm vacation command."""
        self._attr_alarm_state = AlarmControlPanelState.ARMED_VACATION
        self.async_write_ha_state()

    async def async_alarm_trigger(self, code: str | None = None) -> None:
        """Send alarm trigger command."""
        self._attr_alarm_state = AlarmControlPanelState.TRIGGERED
        self.async_write_ha_state()
