"""Test Synthetic Home todo."""

from typing import Any, cast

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

TEST_ENTITY = "todo.tasks"


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.TODO]


@pytest.fixture(name="config_yaml_fixture")
def mock_config_yaml_fixture() -> str:
    """Load the todo list fixture."""
    return f"{FIXTURES}/todo-list-example.yaml"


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
    return cast(dict[str, Any], response[entity_id])["items"]


async def _ws_move(ws_client: Any, entity_id: str, **fields: str) -> dict[str, Any]:
    """Send a todo/item/move websocket command and return the response."""
    await ws_client.send_json_auto_id(
        {"type": "todo/item/move", "entity_id": entity_id, **fields}
    )
    return await ws_client.receive_json()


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


def test_create_todo_item_preserves_explicit_uid() -> None:
    """Test create_todo_item preserves an explicit UID and completed status."""
    item = create_todo_item(
        {"summary": "Explicit", "uid": "custom-uid", "status": "completed"}
    )
    assert item.uid == "custom-uid"
    assert item.status == TodoItemStatus.COMPLETED


def test_create_todo_item_generates_unique_uids() -> None:
    """Test create_todo_item generates unique UIDs when omitted or empty."""
    first = create_todo_item({"summary": "First", "uid": ""})
    second = create_todo_item("Second")
    assert first.uid
    assert second.uid
    assert first.uid != second.uid
    assert second.status == TodoItemStatus.NEEDS_ACTION


def test_create_todo_item_does_not_mutate_input() -> None:
    """Test create_todo_item leaves the caller's attribute dictionary intact."""
    raw = {"summary": "First", "uid": "", "status": "completed"}
    create_todo_item(raw)
    assert raw == {"summary": "First", "uid": "", "status": "completed"}


async def test_todo_list_initial_items(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test initial todo list state and loaded items with generated UIDs."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "2"
    assert state.attributes == {
        "friendly_name": "Tasks",
        "supported_features": 15,
    }

    items = await _get_items(hass, TEST_ENTITY)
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


async def test_todo_add_item(hass: HomeAssistant, setup_integration: None) -> None:
    """Test adding a todo item assigns a new UID and increments state."""
    initial_items = await _get_items(hass, TEST_ENTITY)
    initial_uids = {item["uid"] for item in initial_items}

    await hass.services.async_call(
        TODO_DOMAIN,
        "add_item",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, "item": "New item"},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "3"

    updated_items = await _get_items(hass, TEST_ENTITY)
    assert len(updated_items) == 4
    assert updated_items[:3] == initial_items
    new_item = updated_items[3]
    assert isinstance(new_item["uid"], str) and new_item["uid"]
    assert new_item["uid"] not in initial_uids
    assert {k: v for k, v in new_item.items() if k != "uid"} == {
        "summary": "New item",
        "status": "needs_action",
    }


async def test_todo_update_item(hass: HomeAssistant, setup_integration: None) -> None:
    """Test updating a todo item preserves its UID and updates state."""
    garage_uid = (await _get_items(hass, TEST_ENTITY))[0]["uid"]

    await hass.services.async_call(
        TODO_DOMAIN,
        "update_item",
        service_data={
            ATTR_ENTITY_ID: TEST_ENTITY,
            "item": garage_uid,
            "rename": "Paint the garage door",
            "status": "completed",
        },
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "1"
    items = await _get_items(hass, TEST_ENTITY)
    assert items[0] == {
        "uid": garage_uid,
        "summary": "Paint the garage door",
        "status": "completed",
    }


async def test_todo_remove_item(hass: HomeAssistant, setup_integration: None) -> None:
    """Test removing an incomplete todo item updates state and item list."""
    garage_uid, homework_uid, gift_uid = [
        item["uid"] for item in await _get_items(hass, TEST_ENTITY)
    ]

    await hass.services.async_call(
        TODO_DOMAIN,
        "remove_item",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, "item": homework_uid},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "1"
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == [
        garage_uid,
        gift_uid,
    ]


async def test_todo_remove_completed_items(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test removing completed items leaves only incomplete items."""
    garage_uid, homework_uid, _ = [
        item["uid"] for item in await _get_items(hass, TEST_ENTITY)
    ]

    await hass.services.async_call(
        TODO_DOMAIN,
        "remove_completed_items",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY},
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "2"
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == [
        garage_uid,
        homework_uid,
    ]


async def test_todo_move_item_to_front(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving a todo item to the front when previous_uid is omitted."""
    ws_client = await hass_ws_client(hass)
    first, second, third = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(ws_client, TEST_ENTITY, uid=third)
    assert msg["success"], msg
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == [
        third,
        first,
        second,
    ]


async def test_todo_move_item_forward(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving a todo item forward after a later item."""
    ws_client = await hass_ws_client(hass)
    first, second, third = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(ws_client, TEST_ENTITY, uid=first, previous_uid=third)
    assert msg["success"], msg
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == [
        second,
        third,
        first,
    ]


async def test_todo_move_item_backward(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving a todo item backward after an earlier item."""
    ws_client = await hass_ws_client(hass)
    first, second, third = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(ws_client, TEST_ENTITY, uid=third, previous_uid=first)
    assert msg["success"], msg
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == [
        first,
        third,
        second,
    ]


async def test_todo_move_item_after_self_is_noop(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving a todo item after itself succeeds without changing order."""
    ws_client = await hass_ws_client(hass)
    first, second, third = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(ws_client, TEST_ENTITY, uid=second, previous_uid=second)
    assert msg["success"], msg
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == [
        first,
        second,
        third,
    ]


async def test_todo_move_item_missing_uid_fails(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving a nonexistent UID fails without modifying order."""
    ws_client = await hass_ws_client(hass)
    original = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(ws_client, TEST_ENTITY, uid="missing")
    assert not msg["success"]
    assert msg["error"]["code"] == "failed"
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == original


async def test_todo_move_item_missing_uid_after_self_fails(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving a nonexistent UID after itself fails."""
    ws_client = await hass_ws_client(hass)
    original = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(ws_client, TEST_ENTITY, uid="missing", previous_uid="missing")
    assert not msg["success"]
    assert msg["error"]["code"] == "failed"
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == original


async def test_todo_move_item_missing_previous_uid_fails(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving after a nonexistent previous_uid fails without modifying order."""
    ws_client = await hass_ws_client(hass)
    original = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(
        ws_client, TEST_ENTITY, uid=original[2], previous_uid="missing"
    )
    assert not msg["success"]
    assert msg["error"]["code"] == "failed"
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == original


async def test_todo_move_item_empty_previous_uid_fails(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test moving with an empty string previous_uid fails without modifying order."""
    ws_client = await hass_ws_client(hass)
    original = [item["uid"] for item in await _get_items(hass, TEST_ENTITY)]

    msg = await _ws_move(ws_client, TEST_ENTITY, uid=original[2], previous_uid="")
    assert not msg["success"]
    assert msg["error"]["code"] == "failed"
    assert [item["uid"] for item in await _get_items(hass, TEST_ENTITY)] == original


async def test_update_todo_item_without_uid_raises() -> None:
    """Test updating a todo item with uid=None raises HomeAssistantError."""
    entity = _make_todo_entity([{"summary": "Keep me", "uid": "u1"}])
    with pytest.raises(HomeAssistantError, match="uid is required"):
        await entity.async_update_todo_item(TodoItem(summary="No uid"))


async def test_update_todo_item_with_empty_uid_raises() -> None:
    """Test updating a todo item with an empty UID raises HomeAssistantError."""
    entity = _make_todo_entity([{"summary": "Keep me", "uid": "u1"}])
    with pytest.raises(HomeAssistantError, match="uid is required"):
        await entity.async_update_todo_item(TodoItem(uid="", summary="Empty"))


async def test_update_todo_item_unknown_uid_raises() -> None:
    """Test updating a nonexistent UID raises HomeAssistantError."""
    entity = _make_todo_entity([{"summary": "Keep me", "uid": "u1"}])
    with pytest.raises(HomeAssistantError, match="missing"):
        await entity.async_update_todo_item(TodoItem(uid="missing", summary="Updated"))


async def test_delete_todo_items_is_atomic_on_unknown_uid() -> None:
    """Test deleting with a missing UID leaves valid items untouched."""
    entity = _make_todo_entity([{"summary": "Keep me", "uid": "u1"}])
    with pytest.raises(HomeAssistantError, match="missing"):
        await entity.async_delete_todo_items(["u1", "missing"])
    assert entity.todo_items is not None
    assert [item.uid for item in entity.todo_items] == ["u1"]


async def test_delete_todo_items_empty_list_on_uninitialized_entity() -> None:
    """Test deleting an empty UID list leaves an uninitialized entity unchanged."""
    entity = _make_todo_entity()
    await entity.async_delete_todo_items([])
    assert entity.todo_items is None


async def test_move_todo_item_on_uninitialized_entity_raises() -> None:
    """Test moving an item on an uninitialized entity raises HomeAssistantError."""
    entity = _make_todo_entity()
    with pytest.raises(HomeAssistantError, match="u1"):
        await entity.async_move_todo_item("u1")


async def test_update_todo_item_on_uninitialized_entity_raises() -> None:
    """Test updating an item on an uninitialized entity raises HomeAssistantError."""
    entity = _make_todo_entity()
    with pytest.raises(HomeAssistantError, match="u1"):
        await entity.async_update_todo_item(TodoItem(uid="u1", summary="Nope"))


async def test_delete_todo_items_on_uninitialized_entity_raises() -> None:
    """Test deleting an item on an uninitialized entity raises HomeAssistantError."""
    entity = _make_todo_entity()
    with pytest.raises(HomeAssistantError, match="u1"):
        await entity.async_delete_todo_items(["u1"])
