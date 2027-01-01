"""Test Synthetic Home lawn mower platform."""

from typing import Any

import pytest

from homeassistant.components.lawn_mower import (
    DOMAIN as LAWN_MOWER_DOMAIN,
    SERVICE_DOCK,
    SERVICE_PAUSE,
    SERVICE_START_MOWING,
    SERVICE_STOP,
    LawnMowerActivity,
    LawnMowerEntityFeature,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from custom_components.synthetic_home.lawn_mower import SyntheticHomeLawnMower
from custom_components.synthetic_home.model import ParsedEntity

ALL_SERVICES = (SERVICE_START_MOWING, SERVICE_PAUSE, SERVICE_DOCK, SERVICE_STOP)


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up lawn mower platform."""
    return [Platform.LAWN_MOWER]


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Backyard Mower
    id: lawn_mower.backyard_mower
    state: docked
    attributes:
      supported_features:
        - lawn_mower.LawnMowerEntityFeature.START_MOWING
        - lawn_mower.LawnMowerEntityFeature.PAUSE
        - lawn_mower.LawnMowerEntityFeature.DOCK
        - lawn_mower.LawnMowerEntityFeature.STOP
"""
    ],
)
async def test_lawn_mower_services(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test lawn mower initialization and control services."""
    entity_id = "lawn_mower.backyard_mower"
    expected_features = (
        LawnMowerEntityFeature.START_MOWING
        | LawnMowerEntityFeature.PAUSE
        | LawnMowerEntityFeature.DOCK
        | LawnMowerEntityFeature.STOP
    )

    state = hass.states.get(entity_id)
    assert state
    assert state.state == LawnMowerActivity.DOCKED
    assert state.attributes == {
        "friendly_name": "Backyard Mower",
        "supported_features": expected_features,
    }

    for service, expected_state in (
        (SERVICE_START_MOWING, LawnMowerActivity.MOWING),
        (SERVICE_PAUSE, LawnMowerActivity.PAUSED),
        (SERVICE_STOP, LawnMowerActivity.IDLE),
        (SERVICE_DOCK, LawnMowerActivity.DOCKED),
    ):
        await hass.services.async_call(
            LAWN_MOWER_DOMAIN,
            service,
            service_data={ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )
        state = hass.states.get(entity_id)
        assert state
        assert state.state == expected_state
        assert state.attributes["supported_features"] == expected_features


@pytest.mark.parametrize(
    ("config_yaml", "expected_state"),
    [
        ("entities: [{name: Mower, id: lawn_mower.mower}]", "unknown"),
        ("entities: [{name: Mower, id: lawn_mower.mower, state: unknown}]", "unknown"),
        (
            "entities: [{name: Mower, id: lawn_mower.mower, state: unavailable}]",
            "unknown",
        ),
        (
            "entities: [{name: Mower, id: lawn_mower.mower, state: returning}]",
            LawnMowerActivity.RETURNING,
        ),
        (
            "entities: [{name: Mower, id: lawn_mower.mower, attributes: {activity: mowing}}]",
            LawnMowerActivity.MOWING,
        ),
        (
            "entities: [{name: Mower, id: lawn_mower.mower, state: docked, attributes: {activity: paused}}]",
            LawnMowerActivity.PAUSED,
        ),
        (
            "entities: [{name: Mower, id: lawn_mower.mower, state: docked, attributes: {activity: unknown}}]",
            "unknown",
        ),
    ],
    ids=[
        "omitted_state",
        "unknown_state",
        "unavailable_state",
        "returning_state",
        "activity_attribute",
        "activity_overrides_state",
        "activity_unknown_overrides_state",
    ],
)
async def test_lawn_mower_initial_activity(
    hass: HomeAssistant, setup_integration: None, expected_state: str
) -> None:
    """Test initial activity from state, activity attribute, and defaults."""
    state = hass.states.get("lawn_mower.mower")
    assert state
    assert state.state == expected_state
    assert state.attributes == {
        "friendly_name": "Mower",
        "supported_features": LawnMowerEntityFeature(0),
    }


@pytest.mark.parametrize(
    "config_yaml",
    [
        "entities: [{name: Basic Mower, id: lawn_mower.basic_mower, state: docked}]",
        "entities: [{name: Basic Mower, id: lawn_mower.basic_mower, state: docked, attributes: {supported_features: 0}}]",
    ],
    ids=["default_features", "explicit_zero_features"],
)
async def test_lawn_mower_rejects_unsupported_features(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test mower without supported_features rejects control services."""
    entity_id = "lawn_mower.basic_mower"
    state = hass.states.get(entity_id)
    assert state
    assert state.attributes["supported_features"] == LawnMowerEntityFeature(0)

    for service in ALL_SERVICES:
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                LAWN_MOWER_DOMAIN,
                service,
                service_data={ATTR_ENTITY_ID: entity_id},
                blocking=True,
            )

    state = hass.states.get(entity_id)
    assert state
    assert state.state == LawnMowerActivity.DOCKED


@pytest.mark.parametrize(
    "config_yaml",
    [
        "entities: [{name: Partial Mower, id: lawn_mower.partial_mower, state: docked, attributes: {supported_features: 5, unsupported_extra: ignored}}]"
    ],
)
async def test_lawn_mower_partial_features_and_unsupported_attrs(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test int bitmask feature gating and filtering of unsupported attributes."""
    entity_id = "lawn_mower.partial_mower"
    state = hass.states.get(entity_id)
    assert state
    assert state.attributes == {
        "friendly_name": "Partial Mower",
        "supported_features": (
            LawnMowerEntityFeature.START_MOWING | LawnMowerEntityFeature.DOCK
        ),
    }

    await hass.services.async_call(
        LAWN_MOWER_DOMAIN,
        SERVICE_START_MOWING,
        service_data={ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )
    state = hass.states.get(entity_id)
    assert state
    assert state.state == LawnMowerActivity.MOWING

    for service in (SERVICE_PAUSE, SERVICE_STOP):
        with pytest.raises(HomeAssistantError):
            await hass.services.async_call(
                LAWN_MOWER_DOMAIN,
                service,
                service_data={ATTR_ENTITY_ID: entity_id},
                blocking=True,
            )

    state = hass.states.get(entity_id)
    assert state
    assert state.state == LawnMowerActivity.MOWING


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [({"state": "invalid"}, "invalid"), ({"activity": "invalid"}, "invalid")],
    ids=["invalid_state", "invalid_activity"],
)
def test_lawn_mower_invalid_activity(kwargs: dict[str, Any], match: str) -> None:
    """Test invalid activity or state raises ValueError."""
    entity = ParsedEntity(
        platform="lawn_mower",
        entity_id="lawn_mower.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )
    with pytest.raises(ValueError, match=match):
        SyntheticHomeLawnMower(entity, **kwargs)
