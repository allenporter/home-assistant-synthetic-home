"""Test Synthetic Home alarm_control_panel."""

import pytest

from homeassistant.const import Platform
from homeassistant.components.alarm_control_panel import (
    DOMAIN as ALARM_CONTROL_PANEL_DOMAIN,
    SERVICE_ALARM_ARM_AWAY,
    SERVICE_ALARM_ARM_HOME,
    SERVICE_ALARM_DISARM,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant

from custom_components.synthetic_home.alarm_control_panel import (
    SyntheticHomeAlarmControlPanel,
)
from custom_components.synthetic_home.model import ParsedEntity

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.ALARM_CONTROL_PANEL]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/alarm-system-example.yaml", "alarm_control_panel.alarm")],
)
async def test_alarm_control_panel(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test an alarm control panel device."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "disarmed"
    assert state.attributes == {
        "friendly_name": "Alarm",
        "supported_features": 11,
        "code_format": "number",
        "code_arm_required": False,
        "changed_by": None,
    }

    await hass.services.async_call(
        ALARM_CONTROL_PANEL_DOMAIN,
        SERVICE_ALARM_ARM_HOME,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "armed_home"

    await hass.services.async_call(
        ALARM_CONTROL_PANEL_DOMAIN,
        SERVICE_ALARM_DISARM,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "disarmed"

    await hass.services.async_call(
        ALARM_CONTROL_PANEL_DOMAIN,
        SERVICE_ALARM_ARM_AWAY,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "armed_away"


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        ("entities: [{name: Alarm, id: alarm_control_panel.alarm}]", "unknown"),
        (
            "entities: [{name: Alarm, id: alarm_control_panel.alarm, state: unknown}]",
            "unknown",
        ),
        (
            "entities: [{name: Alarm, id: alarm_control_panel.alarm, state: unavailable}]",
            "unknown",
        ),
    ],
    ids=["omitted", "state_unknown", "state_unavailable"],
)
async def test_alarm_control_panel_initial_unknown_states(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test omitted, unknown, and unavailable states leave alarm state unknown."""
    state = hass.states.get("alarm_control_panel.alarm")
    assert state
    assert state.state == expected_state


@pytest.mark.parametrize("raw_state", ["invalid", ""], ids=["invalid", "empty"])
def test_alarm_control_panel_invalid_state(raw_state: str) -> None:
    """Test invalid alarm state raises ValueError."""
    entity = ParsedEntity(
        platform=ALARM_CONTROL_PANEL_DOMAIN,
        entity_id="alarm_control_panel.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=raw_state,
        attributes={},
    )
    with pytest.raises(ValueError):
        SyntheticHomeAlarmControlPanel(entity, state=entity.state)
