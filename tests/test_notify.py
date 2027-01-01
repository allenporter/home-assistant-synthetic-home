"""Test Synthetic Home notify."""

import pytest

from homeassistant.const import Platform, ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.components.notify import (
    DOMAIN as NOTIFY_DOMAIN,
    NotifyEntityFeature,
    SERVICE_SEND_MESSAGE,
)
from homeassistant.components.notify.const import DATA_COMPONENT

from custom_components.synthetic_home.notify import SyntheticHomeNotifyEntity

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.NOTIFY]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/mobile-phone-example.yaml", "notify.android")],
)
async def test_notify(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test an notify entity."""

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "unknown"
    assert state.attributes == {
        "friendly_name": "Android",
        "supported_features": 0,
    }

    await hass.services.async_call(
        NOTIFY_DOMAIN,
        SERVICE_SEND_MESSAGE,
        service_data={ATTR_ENTITY_ID: test_entity, "message": "Hello"},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get(test_entity)
    assert state
    assert state.state != "unknown"
    assert state.attributes == {
        "friendly_name": "Android",
        "supported_features": 0,
        "last_sent_message": {
            "message": "Hello",
            "title": None,
        },
    }


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Phone
    id: notify.phone
    attributes:
      supported_features:
        - notify.NotifyEntityFeature.TITLE
"""
    ],
)
async def test_notify_supported_features_and_title(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test notify entity with supported_features and title."""
    state = hass.states.get("notify.phone")
    assert state
    assert state.attributes["supported_features"] == NotifyEntityFeature.TITLE

    await hass.services.async_call(
        NOTIFY_DOMAIN,
        SERVICE_SEND_MESSAGE,
        service_data={
            ATTR_ENTITY_ID: "notify.phone",
            "message": "Hello",
            "title": "Alert",
        },
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("notify.phone")
    assert state
    assert state.state != "unknown"
    assert state.attributes == {
        "friendly_name": "Phone",
        "supported_features": NotifyEntityFeature.TITLE,
        "last_sent_message": {
            "message": "Hello",
            "title": "Alert",
        },
    }


@pytest.mark.parametrize(
    "config_yaml",
    [
        """---
entities:
  - name: Phone
    id: notify.phone
"""
    ],
)
async def test_notify_async_send_message_kwargs(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test async_send_message accepts extra keyword arguments."""
    entity = hass.data[DATA_COMPONENT].get_entity("notify.phone")
    assert isinstance(entity, SyntheticHomeNotifyEntity)

    await entity.async_send_message(
        "Hello",
        title="Alert",
        attachment={"url": "https://example.com/image.png"},
    )
    await hass.async_block_till_done()

    state = hass.states.get("notify.phone")
    assert state
    assert state.attributes["last_sent_message"] == {
        "message": "Hello",
        "title": "Alert",
    }
