"""Test Synthetic Home todo."""

from typing import Any

import pytest

from homeassistant.components.todo import (
    DOMAIN as TODO_DOMAIN,
    TodoItem,
    TodoItemStatus,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.todo import (
    SyntheticTodoEntity,
    create_todo_item,
)

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.TODO]


async def _get_items(hass: HomeAssistant, entity_id: str) -> list[dict[str, Any]]:
    """Fetch todo items via the todo.get_items service."""
    response = await hass.services.async_call(
        TODO_DOMAIN,
        "get_items",
        service_data={ATTR_ENTITY_ID: entity_id},
        blocking=True,
        return_response=True,
    )
    assert response is not None
    return response[entity_id]["items"]


def _make_todo_entity(
    todo_items: list[dict[str, Any]] | None = None,
) -> SyntheticTodoEntity:
    """Create a standalone SyntheticTodoEntity for unit tests."""
    entity = ParsedEntity(
        platform=TODO_DOMAIN,
        entity_id="todo.unit_test",
        name="Unit Test",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )
    return SyntheticTodoEntity(entity, todo_items=todo_items)


def test_todo_no_reports_position_attr() -> None:
    """Test SyntheticTodoEntity does not expose stray reports_position."""
    assert not hasattr(SyntheticTodoEntity, "_attr_reports_position")


def test_create_todo_item_uid_and_non_mutation() -> None:
    """Test create_todo_item assigns UIDs, preserves explicit UIDs, and avoids mutation."""
    explicit = create_todo_item(
        {"summary": "Explicit", "uid": "custom-uid", "status": "completed"}
    )
    assert explicit.uid == "custom-uid"
    assert explicit.status == TodoItemStatus.COMPLETED

    raw = {"summary": "First", "uid": "", "status": "completed"}
    first = create_todo_item(raw)
    second = create_todo_item("Second")
    assert raw == {"summary": "First", "uid": "", "status": "completed"}
    assert first.uid
    assert second.uid
    assert first.uid != second.uid
    assert second.status == TodoItemStatus.NEEDS_ACTION


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/todo-list-example.yaml", "todo.tasks")],
)
async def test_todo_list(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test loading and adding items with generated UIDs."""
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "2"
    assert state.attributes == {
        "friendly_name": "Tasks",
        "supported_features": 15,
    }

    items = await _get_items(hass, test_entity)
    uids = [item["uid"] for item in items]
    assert all(isinstance(uid, str) and uid for uid in uids)
    assert len(set(uids)) == 3
    assert [{k: v for k, v in item.items() if k != "uid"} for item in items] == [
        {"summary": "Repair the garage door", "status": "needs_action"},
        {
            "summary": "Homework",
            "description": "Chemistry and English assignments",
            "status": "needs_action",
        },
        {"summary": "Buy gift for Liza", "status": "completed"},
    ]

    await hass.services.async_call(
        TODO_DOMAIN,
        "add_item",
        service_data={ATTR_ENTITY_ID: test_entity, "item": "New item"},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "3"

    updated_items = await _get_items(hass, test_entity)
    assert len(updated_items) == 4
    assert updated_items[:3] == items
    new_item = updated_items[3]
    assert isinstance(new_item["uid"], str) and new_item["uid"]
    assert new_item["uid"] not in uids
    assert {k: v for k, v in new_item.items() if k != "uid"} == {
        "summary": "New item",
        "status": "needs_action",
    }


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/todo-list-example.yaml", "todo.tasks")],
)
async def test_todo_update_and_delete_items(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test updating and deleting todo items via HA services."""
    garage_uid, homework_uid, gift_uid = [
        item["uid"] for item in await _get_items(hass, test_entity)
    ]

    await hass.services.async_call(
        TODO_DOMAIN,
        "update_item",
        service_data={
            ATTR_ENTITY_ID: test_entity,
            "item": garage_uid,
            "rename": "Paint the garage door",
            "status": "completed",
        },
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "1"
    items = await _get_items(hass, test_entity)
    assert items[0] == {
        "uid": garage_uid,
        "summary": "Paint the garage door",
        "status": "completed",
    }

    await hass.services.async_call(
        TODO_DOMAIN,
        "remove_item",
        service_data={ATTR_ENTITY_ID: test_entity, "item": homework_uid},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "0"
    assert [item["uid"] for item in await _get_items(hass, test_entity)] == [
        garage_uid,
        gift_uid,
    ]

    await hass.services.async_call(
        TODO_DOMAIN,
        "remove_completed_items",
        service_data={ATTR_ENTITY_ID: test_entity},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "0"
    assert await _get_items(hass, test_entity) == []


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/todo-list-example.yaml", "todo.tasks")],
)
async def test_todo_move_item(
    hass: HomeAssistant,
    setup_integration: None,
    test_entity: str,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test reordering todo items via the websocket API."""
    ws_client = await hass_ws_client(hass)

    async def ws_call(payload: dict[str, Any]) -> dict[str, Any]:
        await ws_client.send_json_auto_id(payload)
        return await ws_client.receive_json()

    first, second, third = [item["uid"] for item in await _get_items(hass, test_entity)]

    for extra, expected in (
        # Move last item to front, forward after second, backward after first, then self no-op.
        ({"uid": third}, [third, first, second]),
        ({"uid": third, "previous_uid": second}, [first, second, third]),
        ({"uid": third, "previous_uid": first}, [first, third, second]),
        ({"uid": third, "previous_uid": third}, [first, third, second]),
    ):
        msg = await ws_call(
            {"type": "todo/item/move", "entity_id": test_entity, **extra}
        )
        assert msg["success"], msg
        assert [item["uid"] for item in await _get_items(hass, test_entity)] == expected

    # Invalid move requests fail without modifying list order.
    for extra in (
        {"uid": "missing"},
        {"uid": "missing", "previous_uid": "missing"},
        {"uid": third, "previous_uid": "missing"},
        {"uid": third, "previous_uid": ""},
    ):
        msg = await ws_call(
            {"type": "todo/item/move", "entity_id": test_entity, **extra}
        )
        assert not msg["success"]
        assert msg["error"]["code"] == "failed"
        assert [item["uid"] for item in await _get_items(hass, test_entity)] == [
            first,
            third,
            second,
        ]


async def test_todo_entity_error_handling() -> None:
    """Test error paths and atomic delete validation on SyntheticTodoEntity."""
    entity = _make_todo_entity([{"summary": "Keep me", "uid": "u1"}])

    for invalid_item in (TodoItem(summary="No uid"), TodoItem(uid="", summary="Empty")):
        with pytest.raises(HomeAssistantError, match="uid is required"):
            await entity.async_update_todo_item(invalid_item)

    with pytest.raises(HomeAssistantError, match="missing"):
        await entity.async_update_todo_item(TodoItem(uid="missing", summary="Updated"))

    # Atomic delete: valid uid must remain when another uid is missing.
    with pytest.raises(HomeAssistantError, match="missing"):
        await entity.async_delete_todo_items(["u1", "missing"])
    assert entity.todo_items is not None
    assert [item.uid for item in entity.todo_items] == ["u1"]

    empty_entity = _make_todo_entity()
    await empty_entity.async_delete_todo_items([])
    assert empty_entity.todo_items is None

    with pytest.raises(HomeAssistantError, match="u1"):
        await empty_entity.async_move_todo_item("u1")
    with pytest.raises(HomeAssistantError, match="u1"):
        await empty_entity.async_update_todo_item(TodoItem(uid="u1", summary="Nope"))
    with pytest.raises(HomeAssistantError, match="u1"):
        await empty_entity.async_delete_todo_items(["u1"])
