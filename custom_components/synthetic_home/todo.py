"""Todo platform for Synthetic Home."""

import dataclasses
import logging
from typing import Any
import uuid

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.components.todo import (
    TodoListEntity,
    TodoListEntityFeature,
    TodoItem,
    TodoItemStatus,
    DOMAIN as TODO_DOMAIN,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import SyntheticEntity
from .model import ParsedEntity, filter_attributes

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ATTRIBUTES = set(
    {
        "supported_features",
        "todo_items",
    }
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_devices: AddEntitiesCallback
) -> None:
    """Set up todo platform."""
    synthetic_home = hass.data[DOMAIN][entry.entry_id]

    async_add_devices(
        SyntheticTodoEntity(entity, **filter_attributes(entity, SUPPORTED_ATTRIBUTES))
        for entity in synthetic_home.entities
        if entity.platform == TODO_DOMAIN
    )


def create_todo_item(attributes: str | dict[str, Any]) -> TodoItem:
    """Create a todo item from the specified attributes."""
    if isinstance(attributes, str):
        data: dict[str, Any] = {"summary": attributes}
    else:
        data = dict(attributes)
    status = (
        TodoItemStatus.COMPLETED
        if data.pop("status", None) == TodoItemStatus.COMPLETED
        else TodoItemStatus.NEEDS_ACTION
    )
    if not data.get("uid"):
        data["uid"] = str(uuid.uuid4())
    return TodoItem(
        **data,
        status=status,
    )


class SyntheticTodoEntity(SyntheticEntity, TodoListEntity):
    """synthetic_home todo class."""

    def __init__(
        self,
        entity: ParsedEntity,
        *,
        supported_features: TodoListEntityFeature | None = None,
        todo_items: list[dict[str, Any]] | None = None,
    ) -> None:
        """Initialize the SyntheticTodoEntity."""
        super().__init__(entity)
        if supported_features is not None:
            self._attr_supported_features = (
                TodoListEntityFeature(0) | supported_features
            )
        if todo_items is not None:
            self._attr_todo_items = [create_todo_item(item) for item in todo_items]

    def _find_item_index(self, uid: str) -> int:
        """Return the index of the todo item with the given uid."""
        for index, item in enumerate(self._attr_todo_items or ()):
            if item.uid == uid:
                return index
        raise HomeAssistantError(f"Todo item with uid '{uid}' not found")

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Add an item to the To-do list."""
        if not item.uid:
            item = dataclasses.replace(item, uid=str(uuid.uuid4()))
        self._attr_todo_items = [*(self._attr_todo_items or ()), item]
        self.async_write_ha_state()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Update an item in the To-do list."""
        if not item.uid:
            raise HomeAssistantError("Todo item uid is required")
        index = self._find_item_index(item.uid)
        items = list(self._attr_todo_items or ())
        items[index] = item
        self._attr_todo_items = items
        self.async_write_ha_state()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Delete items from the To-do list."""
        if not uids:
            return
        items = self._attr_todo_items or ()
        existing_uids = {item.uid for item in items if item.uid is not None}
        for uid in uids:
            if uid not in existing_uids:
                raise HomeAssistantError(f"Todo item with uid '{uid}' not found")
        uids_to_delete = set(uids)
        self._attr_todo_items = [
            item for item in items if item.uid not in uids_to_delete
        ]
        self.async_write_ha_state()

    async def async_move_todo_item(
        self, uid: str, previous_uid: str | None = None
    ) -> None:
        """Move an item in the To-do list."""
        src_idx = self._find_item_index(uid)
        if uid == previous_uid:
            return
        if previous_uid is not None:
            dst_idx = self._find_item_index(previous_uid) + 1
        else:
            dst_idx = 0
        items = list(self._attr_todo_items or ())
        src_item = items.pop(src_idx)
        if dst_idx > src_idx:
            dst_idx -= 1
        items.insert(dst_idx, src_item)
        self._attr_todo_items = items
        self.async_write_ha_state()
