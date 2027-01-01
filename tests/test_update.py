"""Test Synthetic Home update."""

import pytest

from homeassistant.components.update import (
    ATTR_BACKUP,
    ATTR_INSTALLED_VERSION,
    ATTR_LATEST_VERSION,
    ATTR_RELEASE_SUMMARY,
    ATTR_VERSION,
    DOMAIN as UPDATE_DOMAIN,
    SERVICE_INSTALL,
    UpdateEntityFeature,
)
from homeassistant.const import ATTR_DEVICE_CLASS, ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.update import SyntheticHomeUpdate

FIRMWARE_UPDATE_YAML = """---
entities:
  - name: Router Firmware
    id: update.router_firmware
    attributes:
      device_class: update.UpdateDeviceClass.FIRMWARE
      installed_version: "1.0.0"
      latest_version: "1.2.0"
      release_summary: Security fixes
      supported_features:
        - update.UpdateEntityFeature.INSTALL
        - update.UpdateEntityFeature.SPECIFIC_VERSION
        - update.UpdateEntityFeature.BACKUP
"""


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up update platform."""
    return [Platform.UPDATE]


@pytest.mark.parametrize("config_yaml", [FIRMWARE_UPDATE_YAML])
async def test_update_install_latest(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test update entity attributes and installing the latest version."""
    entity_id = "update.router_firmware"
    state = hass.states.get(entity_id)
    assert state
    assert state.state == "on"
    assert state.attributes[ATTR_DEVICE_CLASS] == "firmware"
    assert state.attributes[ATTR_INSTALLED_VERSION] == "1.0.0"
    assert state.attributes[ATTR_LATEST_VERSION] == "1.2.0"
    assert state.attributes[ATTR_RELEASE_SUMMARY] == "Security fixes"
    assert state.attributes["supported_features"] == (
        UpdateEntityFeature.INSTALL
        | UpdateEntityFeature.SPECIFIC_VERSION
        | UpdateEntityFeature.BACKUP
    )

    await hass.services.async_call(
        UPDATE_DOMAIN,
        SERVICE_INSTALL,
        service_data={ATTR_ENTITY_ID: entity_id, ATTR_BACKUP: True},
        blocking=True,
    )

    state = hass.states.get(entity_id)
    assert state
    assert state.state == "off"
    assert state.attributes[ATTR_INSTALLED_VERSION] == "1.2.0"
    assert state.attributes[ATTR_LATEST_VERSION] == "1.2.0"

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            UPDATE_DOMAIN,
            SERVICE_INSTALL,
            service_data={ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )


@pytest.mark.parametrize("config_yaml", [FIRMWARE_UPDATE_YAML])
async def test_update_install_specific_version(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test installing a specific version leaves update available when older."""
    entity_id = "update.router_firmware"
    await hass.services.async_call(
        UPDATE_DOMAIN,
        SERVICE_INSTALL,
        service_data={ATTR_ENTITY_ID: entity_id, ATTR_VERSION: "1.1.0"},
        blocking=True,
    )

    state = hass.states.get(entity_id)
    assert state
    assert state.state == "on"
    assert state.attributes[ATTR_INSTALLED_VERSION] == "1.1.0"
    assert state.attributes[ATTR_LATEST_VERSION] == "1.2.0"


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Bulb Firmware
    id: update.bulb_firmware
    attributes:
      device_class: firmware
      installed_version: "1.0.0"
      latest_version: "1.1.0"
      release_summary: 42
      supported_features:
        - update.UpdateEntityFeature.INSTALL
"""
    ],
)
async def test_update_feature_gating_and_scalar_coercion(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test plain device_class, release_summary coercion, and feature gating."""
    entity_id = "update.bulb_firmware"
    state = hass.states.get(entity_id)
    assert state
    assert state.state == "on"
    assert state.attributes[ATTR_DEVICE_CLASS] == "firmware"
    assert state.attributes[ATTR_RELEASE_SUMMARY] == "42"
    assert state.attributes["supported_features"] == UpdateEntityFeature.INSTALL

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            UPDATE_DOMAIN,
            SERVICE_INSTALL,
            service_data={ATTR_ENTITY_ID: entity_id, ATTR_VERSION: "1.0.5"},
            blocking=True,
        )

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            UPDATE_DOMAIN,
            SERVICE_INSTALL,
            service_data={ATTR_ENTITY_ID: entity_id, ATTR_BACKUP: True},
            blocking=True,
        )

    state = hass.states.get(entity_id)
    assert state
    assert state.attributes[ATTR_INSTALLED_VERSION] == "1.0.0"


@pytest.mark.parametrize(
    "config_yaml",
    [
        pytest.param(
            'entities: [{name: Hub Firmware, id: update.hub_firmware, attributes: {installed_version: "1.0.0", latest_version: "1.1.0"}}]',
            id="default_features",
        ),
        pytest.param(
            'entities: [{name: Hub Firmware, id: update.hub_firmware, attributes: {installed_version: "1.0.0", latest_version: "1.1.0", supported_features: 0}}]',
            id="explicit_zero_features",
        ),
    ],
)
async def test_update_read_only_default_features(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test update entity defaults to zero features and rejects install."""
    entity_id = "update.hub_firmware"
    state = hass.states.get(entity_id)
    assert state
    assert state.state == "on"
    assert state.attributes["supported_features"] == UpdateEntityFeature(0)

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            UPDATE_DOMAIN,
            SERVICE_INSTALL,
            service_data={ATTR_ENTITY_ID: entity_id},
            blocking=True,
        )


@pytest.mark.parametrize(
    ("config_yaml", "expected_state", "expected_installed", "expected_latest"),
    [
        pytest.param(
            'entities: [{name: App, id: update.app, attributes: {installed_version: "1.0.0", latest_version: "1.0.0"}}]',
            "off",
            "1.0.0",
            "1.0.0",
            id="up_to_date",
        ),
        pytest.param(
            "entities: [{name: App, id: update.app, attributes: {installed_version: 1.0, latest_version: 2.0}}]",
            "on",
            "1.0",
            "2.0",
            id="numeric_yaml_versions",
        ),
        pytest.param(
            'entities: [{name: App, id: update.app, attributes: {installed_version: "1.0.0"}}]',
            "unknown",
            "1.0.0",
            None,
            id="missing_latest_version",
        ),
        pytest.param(
            'entities: [{name: App, id: update.app, attributes: {latest_version: "1.0.0"}}]',
            "unknown",
            None,
            "1.0.0",
            id="missing_installed_version",
        ),
    ],
)
async def test_update_initial_versions_and_state(
    hass: HomeAssistant,
    setup_integration: None,
    expected_state: str,
    expected_installed: str | None,
    expected_latest: str | None,
) -> None:
    """Test initial state and version coercion across YAML inputs."""
    state = hass.states.get("update.app")
    assert state
    assert state.state == expected_state
    assert state.attributes[ATTR_INSTALLED_VERSION] == expected_installed
    assert state.attributes[ATTR_LATEST_VERSION] == expected_latest


def test_update_invalid_device_class() -> None:
    """Test invalid device_class raises ValueError."""
    entity = ParsedEntity(
        platform="update",
        entity_id="update.invalid",
        name="Invalid",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )
    with pytest.raises(ValueError, match="invalid"):
        SyntheticHomeUpdate(entity, device_class="invalid")
