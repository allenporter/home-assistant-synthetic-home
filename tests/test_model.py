"""Tests for synthetic home data model."""

import logging

import pytest
from synthetic_home import common, inventory

from homeassistant.helpers.typing import UNDEFINED

from custom_components.synthetic_home.const import DOMAIN
from custom_components.synthetic_home.model import parse_device_info


def test_parse_device_info_with_area(caplog: pytest.LogCaptureFixture) -> None:
    """Test parse_device_info passes suggested_area without dict mutation."""
    inv_device = inventory.Device(
        name="Thermostat",
        id="thermostat_1",
        area="living_room",
        info=common.DeviceInfo(
            model="Learning Thermostat",
            manufacturer="Nest",
            sw_version="1.0.0",
        ),
    )
    area = inventory.Area(name="Living Room", id="living_room")

    with caplog.at_level(logging.WARNING):
        device_info = parse_device_info(inv_device, area)

    assert device_info.name == "Thermostat"
    assert device_info.identifiers == {(DOMAIN, "thermostat_1")}
    assert device_info.suggested_area == "Living Room"
    assert device_info.model == "Learning Thermostat"
    assert device_info.manufacturer == "Nest"
    assert device_info.sw_version == "1.0.0"
    assert "DeviceInfo" not in caplog.text


def test_parse_device_info_without_area(caplog: pytest.LogCaptureFixture) -> None:
    """Test parse_device_info leaves suggested_area unset when area is None."""
    inv_device = inventory.Device(
        name="Light Switch",
        id="light_switch_1",
    )

    with caplog.at_level(logging.WARNING):
        device_info = parse_device_info(inv_device, None)

    assert device_info.name == "Light Switch"
    assert device_info.identifiers == {(DOMAIN, "light_switch_1")}
    assert device_info.suggested_area is UNDEFINED
    assert "DeviceInfo" not in caplog.text


def test_parse_device_info_missing_id() -> None:
    """Test parse_device_info rejects devices without an id."""
    inv_device = inventory.Device(name="Light Switch", id="light_switch_1")
    inv_device.id = None

    with pytest.raises(ValueError, match="Expected inventory device to have an id"):
        parse_device_info(inv_device, None)
