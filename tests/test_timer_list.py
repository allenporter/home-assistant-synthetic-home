"""Test Synthetic Home timer_list platform."""

from datetime import UTC, datetime, timedelta
from typing import Any, cast

import pytest

from homeassistant.components.timer_list import (
    DATA_COMPONENT,
    DOMAIN as TIMER_LIST_DOMAIN,
    TimerListEntityFeature,
    TimerStatus,
)
from homeassistant.components.timer_list.in_memory import MAX_ARCHIVED_TIMERS
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.synthetic_home.model import ParsedEntity
from custom_components.synthetic_home.timer_list import (
    SyntheticHomeTimerList,
    create_timer_item,
)

TEST_ENTITY = "timer_list.kitchen"

ALL_FEATURES = (
    TimerListEntityFeature.CREATE_TIMER
    | TimerListEntityFeature.PAUSE_TIMER
    | TimerListEntityFeature.CANCEL_TIMER
    | TimerListEntityFeature.FINISH_TIMER
    | TimerListEntityFeature.ADD_TIME
    | TimerListEntityFeature.REMOVE_TIMER
)

EMPTY_INVENTORY = """---
entities:
  - name: Kitchen Timers
    id: timer_list.kitchen
"""

INITIAL_TIMERS_INVENTORY = """---
entities:
  - name: Kitchen Timers
    id: timer_list.kitchen
    attributes:
      timers:
        - name: Pasta
          timer_id: pasta-1
          duration: "00:05:00"
        - name: Eggs
          timer_id: eggs-1
          duration: 180
          status: paused
          paused_remaining: 60
        - name: Tea
          timer_id: tea-1
          duration: "00:02:00"
          status: finished
        - name: Cancelled
          timer_id: cancelled-1
          duration: "00:01:00"
          status: cancelled
"""

PAST_TIMER_INVENTORY = """---
entities:
  - name: Kitchen Timers
    id: timer_list.kitchen
    attributes:
      timers:
        - name: Overdue
          timer_id: overdue-1
          duration: 60
          finishes_at: "2020-01-01T00:00:00Z"
"""

RESTRICTED_FEATURES_INVENTORY = """---
entities:
  - name: Kitchen Timers
    id: timer_list.kitchen
    attributes:
      supported_features:
        - timer_list.TimerListEntityFeature.CREATE_TIMER
        - timer_list.TimerListEntityFeature.CANCEL_TIMER
"""

ZERO_FEATURES_INVENTORY = """---
entities:
  - name: Kitchen Timers
    id: timer_list.kitchen
    attributes:
      supported_features: 0
"""


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up timer_list platform."""
    return [Platform.TIMER_LIST]


def _make_timer_list_entity(
    timers: list[Any] | None = None,
) -> SyntheticHomeTimerList:
    """Create a standalone SyntheticHomeTimerList for unit tests."""
    entity = ParsedEntity(
        platform=TIMER_LIST_DOMAIN,
        entity_id=TEST_ENTITY,
        name="Kitchen Timers",
        device_info=None,
        area_name=None,
        state=None,
        attributes={},
    )
    return SyntheticHomeTimerList(entity, timers=timers)


async def _get_timers(
    hass: HomeAssistant, entity_id: str, status: list[str] | None = None
) -> list[dict[str, Any]]:
    """Fetch timers via timer_list.get_timers."""
    service_data: dict[str, Any] = {ATTR_ENTITY_ID: entity_id}
    if status is not None:
        service_data["status"] = status
    response = await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "get_timers",
        service_data=service_data,
        blocking=True,
        return_response=True,
    )
    assert response is not None
    return cast(dict[str, Any], response[entity_id])["timers"]


@pytest.mark.parametrize("config_yaml", [EMPTY_INVENTORY])
async def test_timer_list_service_smoke(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test empty setup and basic create/pause/unpause/add_time/finish/remove flow."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "0"
    assert state.attributes == {
        "friendly_name": "Kitchen Timers",
        "supported_features": ALL_FEATURES,
    }

    created = await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "create_timer",
        service_data={
            ATTR_ENTITY_ID: TEST_ENTITY,
            "name": "Pasta",
            "duration": "00:05:00",
        },
        blocking=True,
        return_response=True,
    )
    assert created is not None
    pasta_id = cast(dict[str, Any], created[TEST_ENTITY])["timer_id"]

    await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "pause_timer",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, "timer_id": pasta_id},
        blocking=True,
    )
    paused = await _get_timers(hass, TEST_ENTITY, status=["paused"])
    assert len(paused) == 1
    assert 0 < paused[0]["paused_remaining"] <= 300.0

    await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "add_time",
        service_data={
            ATTR_ENTITY_ID: TEST_ENTITY,
            "timer_id": pasta_id,
            "duration": "00:02:00",
        },
        blocking=True,
    )
    timers = await _get_timers(hass, TEST_ENTITY)
    assert timers[0]["created_duration"] == 300.0
    assert 418.0 <= timers[0]["total_duration"] <= 420.0

    await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "finish_timer",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, "timer_id": pasta_id},
        blocking=True,
    )
    await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "remove_timer",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, "timer_id": pasta_id},
        blocking=True,
    )
    assert await _get_timers(hass, TEST_ENTITY) == []


@pytest.mark.parametrize("config_yaml", [INITIAL_TIMERS_INVENTORY])
async def test_timer_list_initial_timers_and_auto_finish(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test initial synthetic timers load with expected statuses and active timers finish."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "1"

    timers = {t["timer_id"]: t for t in await _get_timers(hass, TEST_ENTITY)}
    assert set(timers) == {"pasta-1", "eggs-1", "tea-1", "cancelled-1"}
    assert timers["pasta-1"]["status"] == "active"
    assert timers["pasta-1"]["name"] == "Pasta"
    assert timers["pasta-1"]["created_duration"] == 300.0
    assert timers["pasta-1"]["finishes_at"] is not None
    assert timers["eggs-1"]["status"] == "paused"
    assert timers["eggs-1"]["paused_remaining"] == 60.0
    assert timers["eggs-1"]["finishes_at"] is None
    assert timers["tea-1"]["status"] == "finished"
    assert timers["tea-1"]["ended_at"] is not None
    assert timers["cancelled-1"]["status"] == "cancelled"
    assert timers["cancelled-1"]["ended_at"] is not None

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
    await hass.async_block_till_done()

    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "0"
    finished = await _get_timers(hass, TEST_ENTITY, status=["finished"])
    assert {t["timer_id"] for t in finished} == {"pasta-1", "tea-1"}


@pytest.mark.parametrize("config_yaml", [PAST_TIMER_INVENTORY])
async def test_timer_list_past_finishes_at_completes_on_attach(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test an initial active timer whose finishes_at is in the past finishes after attach."""
    finished = await _get_timers(hass, TEST_ENTITY, status=["finished"])
    assert [t["timer_id"] for t in finished] == ["overdue-1"]
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.state == "0"


@pytest.mark.parametrize("config_yaml", [INITIAL_TIMERS_INVENTORY])
async def test_timer_list_websocket_subscribe_smoke(
    hass: HomeAssistant,
    setup_integration: None,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test timer_list websocket subscribe delivers initial snapshot and change events."""
    ws_client = await hass_ws_client(hass)

    await ws_client.send_json_auto_id(
        {"type": "timer_list/item/subscribe", "entity_id": TEST_ENTITY}
    )
    sub_result = await ws_client.receive_json()
    assert sub_result["success"], sub_result

    snapshot = await ws_client.receive_json()
    assert snapshot["event"]["type"] == "timers"
    assert len(snapshot["event"]["timers"]) == 4

    await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "unpause_timer",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, "timer_id": "eggs-1"},
        blocking=True,
    )
    change = await ws_client.receive_json()
    assert change["event"]["type"] == "change"
    assert change["event"]["event_type"] == "unpaused"
    assert change["event"]["timer"]["timer_id"] == "eggs-1"


@pytest.mark.parametrize(
    ("config_yaml", "expected_features"),
    [
        pytest.param(
            RESTRICTED_FEATURES_INVENTORY,
            TimerListEntityFeature.CREATE_TIMER | TimerListEntityFeature.CANCEL_TIMER,
            id="restricted",
        ),
        pytest.param(
            ZERO_FEATURES_INVENTORY,
            TimerListEntityFeature(0),
            id="zero",
        ),
    ],
)
async def test_timer_list_supported_features_override(
    hass: HomeAssistant,
    setup_integration: None,
    expected_features: TimerListEntityFeature,
) -> None:
    """Test supported_features overrides the default feature flags including zero."""
    state = hass.states.get(TEST_ENTITY)
    assert state
    assert state.attributes["supported_features"] == expected_features


@pytest.mark.parametrize("config_yaml", [RESTRICTED_FEATURES_INVENTORY])
async def test_timer_list_disallowed_service_rejected(
    hass: HomeAssistant, setup_integration: None
) -> None:
    """Test services excluded from supported_features are rejected."""
    created = await hass.services.async_call(
        TIMER_LIST_DOMAIN,
        "create_timer",
        service_data={ATTR_ENTITY_ID: TEST_ENTITY, "duration": "00:01:00"},
        blocking=True,
        return_response=True,
    )
    assert created is not None
    timer_id = cast(dict[str, Any], created[TEST_ENTITY])["timer_id"]

    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            TIMER_LIST_DOMAIN,
            "pause_timer",
            service_data={ATTR_ENTITY_ID: TEST_ENTITY, "timer_id": timer_id},
            blocking=True,
        )
    assert await _get_timers(hass, TEST_ENTITY, status=["paused"]) == []


@pytest.mark.parametrize("config_yaml", [INITIAL_TIMERS_INVENTORY])
async def test_timer_list_unload_cancels_scheduled_timers(
    hass: HomeAssistant,
    setup_integration: None,
    config_entry: MockConfigEntry,
) -> None:
    """Test unloading cancels pending timer finish callbacks cleanly."""
    entity = hass.data[DATA_COMPONENT].get_entity(TEST_ENTITY)
    assert isinstance(entity, SyntheticHomeTimerList)

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=10))
    await hass.async_block_till_done()
    timers = {timer.timer_id: timer for timer in entity.timers}
    assert timers["pasta-1"].status == TimerStatus.ACTIVE


def test_create_timer_item_fields_timezone_and_non_mutation() -> None:
    """Test create_timer_item parses explicit timestamps in UTC and preserves input."""
    now = datetime(2027, 1, 1, 20, 0, tzinfo=UTC)
    raw = {
        "name": "Roast",
        "timer_id": "roast-1",
        "duration": "00:10:00",
        "created_duration": "00:30:00",
        "total_duration": "00:45:00",
        "created_at": "2027-01-01T21:50:00+02:00",
        "finishes_at": "2027-01-01T20:35:00Z",
    }
    expected_raw = dict(raw)
    item = create_timer_item(raw, now)
    assert item.timer_id == "roast-1"
    assert item.name == "Roast"
    assert item.status == TimerStatus.ACTIVE
    assert item.created_duration == timedelta(minutes=30)
    assert item.total_duration == timedelta(minutes=45)
    assert item.created_at == datetime(2027, 1, 1, 19, 50, tzinfo=UTC)
    assert item.finishes_at == datetime(2027, 1, 1, 20, 35, tzinfo=UTC)
    assert raw == expected_raw


def test_create_timer_item_duration_fallback_and_paused_defaults() -> None:
    """Test duration fallback when created_duration is None and paused defaults."""
    now = datetime(2027, 1, 1, 20, 0, tzinfo=UTC)
    item = create_timer_item(
        {"created_duration": None, "duration": 120, "status": "paused"}, now
    )
    assert item.timer_id
    assert item.status == TimerStatus.PAUSED
    assert item.created_duration == timedelta(seconds=120)
    assert item.paused_remaining == timedelta(seconds=120)
    assert item.finishes_at is None
    assert item.ended_at is None


def test_timer_list_trims_initial_archived_timers() -> None:
    """Test initial archived timers are capped to the most recent MAX_ARCHIVED_TIMERS."""
    base = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
    total = MAX_ARCHIVED_TIMERS + 5
    timers = [
        {
            "timer_id": f"done-{idx}",
            "duration": 60,
            "status": "finished",
            "ended_at": (base + timedelta(minutes=idx)).isoformat(),
        }
        for idx in range(total)
    ]
    entity = _make_timer_list_entity(timers=timers)
    assert [timer.timer_id for timer in entity.timers] == [
        f"done-{idx}" for idx in range(5, total)
    ]


@pytest.mark.parametrize(
    ("timers", "exc_type", "match"),
    [
        pytest.param("not-a-list", TypeError, "list", id="timers_not_list"),
        pytest.param(["Pasta"], TypeError, "dict", id="item_not_dict"),
        pytest.param([None], TypeError, "dict", id="item_none"),
        pytest.param(
            [{"timer_id": 1, "duration": 60}], TypeError, "timer_id", id="int_timer_id"
        ),
        pytest.param(
            [{"timer_id": False, "duration": 60}],
            TypeError,
            "timer_id",
            id="bool_timer_id",
        ),
        pytest.param([{"name": 42, "duration": 60}], TypeError, "name", id="int_name"),
        pytest.param([{"name": "Missing"}], ValueError, "duration", id="no_duration"),
        pytest.param(
            [{"duration": 60, "status": "bogus"}],
            ValueError,
            "bogus",
            id="invalid_status",
        ),
        pytest.param(
            [{"timer_id": "dup", "duration": 60}, {"timer_id": "dup", "duration": 120}],
            ValueError,
            "Duplicate timer_id 'dup'",
            id="duplicate_id",
        ),
    ],
)
def test_timer_list_validation_errors(
    timers: Any, exc_type: type[Exception], match: str
) -> None:
    """Test invalid initial timer configurations fail loudly."""
    with pytest.raises(exc_type, match=match):
        _make_timer_list_entity(timers=timers)
