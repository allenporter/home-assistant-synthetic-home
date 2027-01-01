"""Select platform for Synthetic Home."""

from homeassistant.components.select import (
    DOMAIN as SELECT_DOMAIN,
    SelectEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

SUPPORTED_ATTRIBUTES = {
    "options",
    "current_option",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up select platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticHomeSelect(
            entity,
            state=entity.state,
            **filter_attributes(entity, SUPPORTED_ATTRIBUTES),
        )
        for entity in synthetic_home.entities
        if entity.platform == SELECT_DOMAIN
    )


class SyntheticHomeSelect(SyntheticEntity, SelectEntity):
    """synthetic_home select class."""

    def __init__(
        self,
        entity: ParsedEntity,
        state: str | None = None,
        *,
        options: list[str] | None = None,
        current_option: str | None = None,
    ) -> None:
        """Initialize SyntheticHomeSelect."""
        super().__init__(entity)
        if options is not None:
            if not isinstance(options, list):
                raise TypeError(
                    f"Expected type 'list' for 'options', got: {type(options).__name__}"
                )
            for option in options:
                if not isinstance(option, str):
                    raise TypeError(
                        f"Expected str for 'options', got: {type(option).__name__}"
                    )
            self._attr_options = list(options)
        else:
            self._attr_options = []
        selected_option = current_option if current_option is not None else state
        if selected_option is not None:
            if not isinstance(selected_option, str):
                raise TypeError(
                    "Expected type 'str' for 'current_option'/'state', "
                    f"got: {type(selected_option).__name__}"
                )
            self._attr_current_option = selected_option

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        self._attr_current_option = option
        self.async_write_ha_state()
