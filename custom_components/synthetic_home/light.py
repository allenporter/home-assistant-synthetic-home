"""Light platform for Synthetic Home."""

from collections.abc import Iterable, Sequence
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ATTR_HS_COLOR,
    ATTR_RGBW_COLOR,
    ATTR_RGBWW_COLOR,
    ATTR_RGB_COLOR,
    ATTR_XY_COLOR,
    ColorMode,
    DOMAIN as LIGHT_DOMAIN,
    EFFECT_OFF,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from synthetic_home.common import StateValue

from . import SyntheticHomeConfigEntry
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = {
    "supported_color_modes",
    "supported_features",
    "color_mode",
    "brightness",
    "color_temp_kelvin",
    "min_color_temp_kelvin",
    "max_color_temp_kelvin",
    "hs_color",
    "xy_color",
    "rgb_color",
    "rgbw_color",
    "rgbww_color",
    "effect",
    "effect_list",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SyntheticHomeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up light platform."""
    synthetic_home = entry.runtime_data

    async_add_entities(
        SyntheticHomeLight(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == LIGHT_DOMAIN
    )


class SyntheticHomeLight(SyntheticEntity, LightEntity):
    """synthetic_home light class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: StateValue | None = None,
        supported_color_modes: Iterable[ColorMode | str] | None = None,
        color_mode: ColorMode | None = None,
        *,
        supported_features: LightEntityFeature | None = None,
        brightness: int | None = None,
        color_temp_kelvin: int | None = None,
        min_color_temp_kelvin: int | None = None,
        max_color_temp_kelvin: int | None = None,
        hs_color: Sequence[float | str] | None = None,
        xy_color: Sequence[float | str] | None = None,
        rgb_color: Sequence[int | str] | None = None,
        rgbw_color: Sequence[int | str] | None = None,
        rgbww_color: Sequence[int | str] | None = None,
        effect: str | None = None,
        effect_list: list[str] | None = None,
    ) -> None:
        """Initialize the device."""
        super().__init__(entity)
        # Convert list/iterable values from YAML into a set so LightEntity's
        # effect color-mode check (`supported_color_modes | {ColorMode.ONOFF}`) works.
        self._attr_supported_color_modes = (
            {ColorMode(mode) for mode in supported_color_modes}
            if supported_color_modes is not None
            else None
        )
        if supported_features is not None:
            self._attr_supported_features = LightEntityFeature(0) | supported_features
        self._attr_is_on = state is not None and state == "on"
        if brightness is not None and brightness > 0:
            self._attr_is_on = True
        self._attr_color_mode = color_mode
        self._attr_brightness = brightness
        self._attr_color_temp_kelvin = color_temp_kelvin
        if min_color_temp_kelvin is not None:
            self._attr_min_color_temp_kelvin = min_color_temp_kelvin
        if max_color_temp_kelvin is not None:
            self._attr_max_color_temp_kelvin = max_color_temp_kelvin
        if hs_color is not None:
            hue, saturation = hs_color
            self._attr_hs_color = (float(hue), float(saturation))
        if xy_color is not None:
            x_val, y_val = xy_color
            self._attr_xy_color = (float(x_val), float(y_val))
        if rgb_color is not None:
            red, green, blue = rgb_color
            self._attr_rgb_color = (int(red), int(green), int(blue))
        if rgbw_color is not None:
            red, green, blue, white = rgbw_color
            self._attr_rgbw_color = (int(red), int(green), int(blue), int(white))
        if rgbww_color is not None:
            red, green, blue, cold_white, warm_white = rgbww_color
            self._attr_rgbww_color = (
                int(red),
                int(green),
                int(blue),
                int(cold_white),
                int(warm_white),
            )
        self._attr_effect = effect
        self._attr_effect_list = effect_list

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the light."""
        if (brightness := kwargs.get(ATTR_BRIGHTNESS)) is not None:
            self._attr_brightness = brightness
        if (color_temp_kelvin := kwargs.get(ATTR_COLOR_TEMP_KELVIN)) is not None:
            self._attr_color_temp_kelvin = color_temp_kelvin
            self._attr_color_mode = ColorMode.COLOR_TEMP
        if (hs_color := kwargs.get(ATTR_HS_COLOR)) is not None:
            self._attr_hs_color = hs_color
            self._attr_color_mode = ColorMode.HS
        if (xy_color := kwargs.get(ATTR_XY_COLOR)) is not None:
            self._attr_xy_color = xy_color
            self._attr_color_mode = ColorMode.XY
        if (rgb_color := kwargs.get(ATTR_RGB_COLOR)) is not None:
            self._attr_rgb_color = rgb_color
            self._attr_color_mode = ColorMode.RGB
        if (rgbw_color := kwargs.get(ATTR_RGBW_COLOR)) is not None:
            self._attr_rgbw_color = rgbw_color
            self._attr_color_mode = ColorMode.RGBW
        if (rgbww_color := kwargs.get(ATTR_RGBWW_COLOR)) is not None:
            self._attr_rgbww_color = rgbww_color
            self._attr_color_mode = ColorMode.RGBWW
        if (effect := kwargs.get(ATTR_EFFECT)) is not None:
            self._attr_effect = effect
            if (
                effect == EFFECT_OFF
                and self._attr_supported_color_modes
                and self._attr_color_mode not in self._attr_supported_color_modes
            ):
                # Restore a supported color mode so LightEntity accepts EFFECT_OFF
                # when an effect had used ONOFF/BRIGHTNESS on a color/CT light.
                self._attr_color_mode = min(self._attr_supported_color_modes)
        # FLASH/TRANSITION are forwarded in kwargs when declared in supported_features
        # but have no persistent LightEntity state attributes.
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:  # pylint: disable=unused-argument
        """Turn off the light."""
        self._attr_is_on = False
        self.async_write_ha_state()
