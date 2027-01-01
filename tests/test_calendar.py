"""Test Synthetic Home calendar."""

import datetime as dt
from typing import Any

import pytest

from homeassistant.components.calendar import (
    DOMAIN as CALENDAR_DOMAIN,
)
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant, ServiceResponse
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.synthetic_home.calendar import (
    SyntheticCalendarEntity,
    create_event,
)

from .conftest import FIXTURES


@pytest.fixture(name="platforms")
def mock_platforms() -> list[Platform]:
    """Set up platform."""
    return [Platform.CALENDAR]


@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/calendar-example.yaml", "calendar.personal")],
)
async def test_calendar(
    hass: HomeAssistant, setup_integration: None, test_entity: str
) -> None:
    """Test calendar."""

    async def get_events(**kwargs: Any) -> ServiceResponse:
        response = await hass.services.async_call(
            CALENDAR_DOMAIN,
            "get_events",
            service_data={
                ATTR_ENTITY_ID: test_entity,
                "duration": "24:00",  # 1 day
                **kwargs,
            },
            blocking=True,
            return_response=True,
        )
        return response

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes == {
        "friendly_name": "Calendar Personal",
        "supported_features": 7,
    }

    response = await get_events()
    assert response == {
        "calendar.personal": {
            "events": [],
        }
    }
    response = await get_events(start_date_time="1997-07-14 00:00:00")
    assert response == {
        "calendar.personal": {
            "events": [
                {
                    "summary": "Bastille Day",
                    "start": "1997-07-14T17:00:00+00:00",
                    "end": "1997-07-15T04:00:00+00:00",
                },
            ],
        }
    }
    response = await get_events(start_date_time="1997-07-15 00:00:00")
    assert response == {
        "calendar.personal": {
            "events": [],
        }
    }

    await hass.services.async_call(
        CALENDAR_DOMAIN,
        "create_event",
        service_data={
            ATTR_ENTITY_ID: test_entity,
            "summary": "New item",
            "start_date": "2025-04-01",
            "end_date": "2025-04-02",
        },
        blocking=True,
    )
    await hass.async_block_till_done()

    response = await get_events(start_date_time="2025-04-01 00:00:00")
    assert response == {
        "calendar.personal": {
            "events": [
                {
                    "summary": "New item",
                    "start": "2025-04-01",
                    "end": "2025-04-02",
                },
            ],
        }
    }


def test_calendar_no_reports_position_attr() -> None:
    """Test SyntheticCalendarEntity does not expose stray reports_position."""
    assert not hasattr(SyntheticCalendarEntity, "_attr_reports_position")


def test_create_event_uid() -> None:
    """Test create_event preserves explicit uid and generates one otherwise."""
    base = {
        "start": "2027-01-01T10:00:00+00:00",
        "end": "2027-01-01T11:00:00+00:00",
    }
    explicit = create_event({**base, "summary": "Explicit", "uid": "custom-uid"})
    assert explicit.uid == "custom-uid"

    first = create_event({**base, "summary": "First"})
    second = create_event({**base, "summary": "Second"})
    assert first.uid
    assert second.uid
    assert first.uid != second.uid


@pytest.mark.freeze_time("2027-01-01T12:00:00+00:00")
@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/calendar-example.yaml", "calendar.personal")],
)
async def test_calendar_event_selection(
    hass: HomeAssistant,
    setup_integration: None,
    test_entity: str,
) -> None:
    """Test event property returns the earliest active or upcoming event."""
    now = dt_util.now()

    async def add_event(summary: str, **fields: Any) -> None:
        await hass.services.async_call(
            CALENDAR_DOMAIN,
            "create_event",
            service_data={ATTR_ENTITY_ID: test_entity, "summary": summary, **fields},
            blocking=True,
        )
        await hass.async_block_till_done()

    # Event ending exactly at now is excluded (half-open [start, end) window).
    await add_event(
        "Just ended",
        start_date_time=(now - dt.timedelta(hours=1)).isoformat(),
        end_date_time=now.isoformat(),
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert "message" not in state.attributes

    # Add a later upcoming event before an earlier all-day and timed event.
    tomorrow = now.date() + dt.timedelta(days=1)
    await add_event(
        "Later event",
        start_date_time=(now + dt.timedelta(hours=36)).isoformat(),
        end_date_time=(now + dt.timedelta(hours=37)).isoformat(),
    )
    await add_event(
        "All-day tomorrow",
        start_date=tomorrow.isoformat(),
        end_date=(tomorrow + dt.timedelta(days=1)).isoformat(),
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes["message"] == "All-day tomorrow"

    await add_event(
        "Sooner event",
        start_date_time=(now + dt.timedelta(hours=1)).isoformat(),
        end_date_time=(now + dt.timedelta(hours=2)).isoformat(),
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes["message"] == "Sooner event"

    # Add an active event and verify state flips on.
    await add_event(
        "Active event",
        start_date_time=(now - dt.timedelta(minutes=30)).isoformat(),
        end_date_time=(now + dt.timedelta(minutes=30)).isoformat(),
    )
    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"
    assert state.attributes["message"] == "Active event"


@pytest.mark.freeze_time("2027-01-01T12:00:00+00:00")
@pytest.mark.parametrize(
    ("config_yaml_fixture", "test_entity"),
    [(f"{FIXTURES}/calendar-example.yaml", "calendar.personal")],
)
async def test_calendar_update_and_delete_event(
    hass: HomeAssistant,
    setup_integration: None,
    test_entity: str,
    hass_client: ClientSessionGenerator,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Test updating and deleting calendar events via websocket API."""
    assert await async_setup_component(hass, "api", {})
    client = await hass_client()
    ws_client = await hass_ws_client(hass)

    async def ws_call(payload: dict[str, Any]) -> dict[str, Any]:
        await ws_client.send_json_auto_id(payload)
        return await ws_client.receive_json()

    now = dt_util.now()
    start = now - dt.timedelta(minutes=30)
    end = now + dt.timedelta(minutes=30)

    await hass.services.async_call(
        CALENDAR_DOMAIN,
        "create_event",
        service_data={
            ATTR_ENTITY_ID: test_entity,
            "summary": "Original",
            "location": "Office",
            "description": "Initial notes",
            "start_date_time": start.isoformat(),
            "end_date_time": end.isoformat(),
        },
        blocking=True,
    )
    await hass.services.async_call(
        CALENDAR_DOMAIN,
        "create_event",
        service_data={
            ATTR_ENTITY_ID: test_entity,
            "summary": "Follow-up",
            "start_date_time": (now + dt.timedelta(hours=2)).isoformat(),
            "end_date_time": (now + dt.timedelta(hours=3)).isoformat(),
        },
        blocking=True,
    )
    await hass.async_block_till_done()

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"
    assert state.attributes["message"] == "Original"
    assert state.attributes["location"] == "Office"
    assert state.attributes["description"] == "Initial notes"

    # Fetch event uid from the calendar HTTP API.
    resp = await client.get(
        f"/api/calendars/{test_entity}",
        params={"start": start.isoformat(), "end": end.isoformat()},
    )
    assert resp.status == 200
    events = await resp.json()
    assert len(events) == 1
    uid = events[0]["uid"]
    assert uid

    # Update the event and verify omitted optional fields are cleared.
    msg = await ws_call(
        {
            "type": "calendar/event/update",
            "entity_id": test_entity,
            "uid": uid,
            "event": {
                "summary": "Updated",
                "dtstart": start.isoformat(),
                "dtend": end.isoformat(),
            },
        }
    )
    assert msg["success"], msg

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "on"
    assert state.attributes["message"] == "Updated"
    assert state.attributes["location"] == ""
    assert state.attributes["description"] == ""

    # Updating a missing uid fails.
    msg = await ws_call(
        {
            "type": "calendar/event/update",
            "entity_id": test_entity,
            "uid": "missing-uid",
            "event": {
                "summary": "Nope",
                "dtstart": start.isoformat(),
                "dtend": end.isoformat(),
            },
        }
    )
    assert not msg["success"]
    assert msg["error"]["code"] == "failed"

    # Delete the active event and verify state advances to the upcoming event.
    msg = await ws_call(
        {
            "type": "calendar/event/delete",
            "entity_id": test_entity,
            "uid": uid,
        }
    )
    assert msg["success"], msg

    state = hass.states.get(test_entity)
    assert state
    assert state.state == "off"
    assert state.attributes["message"] == "Follow-up"

    # Deleting the same uid again fails.
    msg = await ws_call(
        {
            "type": "calendar/event/delete",
            "entity_id": test_entity,
            "uid": uid,
        }
    )
    assert not msg["success"]
    assert msg["error"]["code"] == "failed"
