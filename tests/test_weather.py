"""Test Synthetic Home weather."""

from typing import Any, cast

import pytest

from homeassistant.const import Platform
from homeassistant.components.weather import (
    DOMAIN as WEATHER_DOMAIN,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant

from .conftest import FIXTURES

TEST_ENTITY = "weather.home"


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up test platform."""
    return [Platform.WEATHER]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/weather-example.yaml", TEST_ENTITY)],
)
async def test_weather_entity(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test weather entity."""

    state = hass.states.get(test_entity)
    assert state
    # Fair conditions
    assert state.state == "sunny"
    assert state.attributes.get("friendly_name") == "Home"
    assert state.attributes.get("humidity") == 60
    assert state.attributes.get("temperature") == 22.2
    assert state.attributes.get("temperature_unit") == "°C"
    assert state.attributes.get("wind_speed") == 8.05
    assert state.attributes.get("wind_speed_unit") == "km/h"

    async def get_forecast(forecast_type: str) -> list[dict[str, Any]]:
        response = await hass.services.async_call(
            WEATHER_DOMAIN,
            "get_forecasts",
            target={ATTR_ENTITY_ID: test_entity, "type": forecast_type},
            blocking=True,
            return_response=True,
        )
        await hass.async_block_till_done()
        assert response is not None
        entity_response = cast(dict[str, Any], response.get(test_entity, {}))
        return cast(list[dict[str, Any]], entity_response.get("forecast", []))

    # Verify daily forecast
    forecast = await get_forecast("daily")
    assert [
        (condition.get("condition"), condition.get("temperature"))
        for condition in forecast
    ] == [
        ("cloudy", 15.6),
        ("rainy", 10.0),
    ]

    # Verify hourly forecast
    forecast = await get_forecast("hourly")
    assert [
        (condition.get("condition"), condition.get("temperature"))
        for condition in forecast
    ] == [
        ("sunny", 22.2),
        ("sunny", 22.2),
        ("cloudy", 15.6),
        ("cloudy", 15.6),
    ]

    # Verify twice daily forecast
    forecast = await get_forecast("twice_daily")
    assert [
        (
            condition.get("condition"),
            condition.get("temperature"),
            condition.get("is_daytime"),
        )
        for condition in forecast
    ] == [
        ("sunny", 22.2, True),
        ("cloudy", 15.6, False),
        ("rainy", 10.0, True),
        ("cloudy", 15.6, False),
    ]
