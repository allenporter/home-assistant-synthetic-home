"""Test Synthetic Home siren."""

import pytest

from homeassistant.components.siren import (
    ATTR_DURATION,
    ATTR_TONE,
    ATTR_VOLUME_LEVEL,
    DOMAIN as SIREN_DOMAIN,
    SirenEntityFeature,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TOGGLE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from .conftest import FIXTURES

TONES_INVENTORY = """
---
entities:
  - name: Entry Chime
    id: siren.chime
    state: "on"
    attributes:
      available_tones:
        - chime
        - beep
      supported_features:
        - siren.SirenEntityFeature.TONES
        - siren.SirenEntityFeature.VOLUME_SET
        - siren.SirenEntityFeature.DURATION
"""

TONES_WITHOUT_FEATURE_INVENTORY = """
---
entities:
  - name: Entry Chime
    id: siren.chime
    state: "off"
    attributes:
      is_on: true
      available_tones:
        - chime
"""


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up siren platform."""
    return [Platform.SIREN]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/alarm-system-example.yaml", "siren.alarm")],
)
async def test_siren_services(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test siren state and turn_on, turn_off, and toggle services."""
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Alarm",
        "supported_features": (
            SirenEntityFeature.TURN_ON
            | SirenEntityFeature.TURN_OFF
            | SirenEntityFeature.VOLUME_SET
        ),
    }

    await hass.services.async_call(
        SIREN_DOMAIN,
        SERVICE_TURN_ON,
        service_data={ATTR_ENTITY_ID: test_entity, ATTR_VOLUME_LEVEL: 0.5},
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"

    await hass.services.async_call(
        SIREN_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"

    await hass.services.async_call(
        SIREN_DOMAIN,
        SERVICE_TOGGLE,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"


@pytest.mark.parametrize("config_yaml", [TONES_INVENTORY])
async def test_siren_tones_and_options(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test siren available_tones, duration, and tone validation."""
    test_entity = "siren.chime"
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "friendly_name": "Entry Chime",
        "available_tones": ["chime", "beep"],
        "supported_features": (
            SirenEntityFeature.TURN_ON
            | SirenEntityFeature.TURN_OFF
            | SirenEntityFeature.TONES
            | SirenEntityFeature.VOLUME_SET
            | SirenEntityFeature.DURATION
        ),
    }

    await hass.services.async_call(
        SIREN_DOMAIN,
        SERVICE_TURN_OFF,
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"

    await hass.services.async_call(
        SIREN_DOMAIN,
        SERVICE_TURN_ON,
        service_data={
            ATTR_ENTITY_ID: test_entity,
            ATTR_TONE: "beep",
            ATTR_VOLUME_LEVEL: 0.8,
            ATTR_DURATION: 5,
        },
        blocking=True,
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            SIREN_DOMAIN,
            SERVICE_TURN_ON,
            service_data={ATTR_ENTITY_ID: test_entity, ATTR_TONE: "unknown"},
            blocking=True,
        )


@pytest.mark.parametrize("config_yaml", [TONES_WITHOUT_FEATURE_INVENTORY])
async def test_siren_is_on_and_tones_gated_by_feature(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test is_on initialization and hiding available_tones without TONES feature."""
    state = hass.states.get("siren.chime")
    assert state
    assert state.state == "on"
    assert state.attributes == {
        "friendly_name": "Entry Chime",
        "supported_features": (
            SirenEntityFeature.TURN_ON | SirenEntityFeature.TURN_OFF
        ),
    }


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        (
            "---\nentities:\n  - name: Unquoted On\n    id: siren.chime\n    state: on\n",
            "on",
        ),
        (
            "---\nentities:\n  - name: Unquoted True\n    id: siren.chime\n    state: true\n",
            "on",
        ),
        (
            "---\nentities:\n  - name: Unset\n    id: siren.chime\n",
            "unknown",
        ),
        (
            "---\nentities:\n  - name: Zero Features\n    id: siren.chime\n"
            '    state: "off"\n    attributes:\n      supported_features: 0\n',
            "off",
        ),
    ],
    ids=["unquoted_on", "unquoted_true", "unset_state", "zero_features"],
)
async def test_siren_initial_state_and_default_features(
    hass: HomeAssistant,
    setup_integration: None,
    expected_state: str,
) -> None:
    """Test initial state parsing and default TURN_ON/TURN_OFF features."""
    state = hass.states.get("siren.chime")
    assert state
    assert state.state == expected_state
    assert state.attributes["supported_features"] == (
        SirenEntityFeature.TURN_ON | SirenEntityFeature.TURN_OFF
    )
