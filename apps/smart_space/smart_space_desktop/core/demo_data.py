"""Sample data shown ONLY in Demo Mode (the UI marks it with the DEMO badge)."""

from __future__ import annotations

from datetime import datetime, timedelta


def _ago(minutes: int) -> str:
    return (datetime.now() - timedelta(minutes=minutes)).isoformat(timespec="seconds")


DEVICES: list[dict[str, object]] = [
    {"id": "d1", "slug": "ceiling_light", "name": "Ceiling Light", "type": "light", "availability": "online",
     "capabilities": ["on_off", "brightness"], "state": {"on": True, "brightness": 72}, "room_id": "r1"},
    {"id": "d2", "slug": "desk_lamp", "name": "Desk Lamp", "type": "light", "availability": "online",
     "capabilities": ["on_off", "brightness"], "state": {"on": False, "brightness": 40}, "room_id": "r4"},
    {"id": "d3", "slug": "thermostat", "name": "Thermostat", "type": "climate", "availability": "online",
     "capabilities": ["temperature"], "state": {"temperature": 22.5, "target": 23}, "room_id": "r1"},
    {"id": "d4", "slug": "door_sensor", "name": "Door Sensor", "type": "sensor", "availability": "online",
     "capabilities": [], "state": {"contact": "closed"}, "room_id": "r3"},
    {"id": "d5", "slug": "air_purifier", "name": "Air Purifier", "type": "switch", "availability": "online",
     "capabilities": ["on_off"], "state": {"on": True}, "room_id": "r2"},
    {"id": "d6", "slug": "kitchen_plug", "name": "Kitchen Plug", "type": "switch", "availability": "offline",
     "capabilities": ["on_off"], "state": {"on": False}, "room_id": "r3"},
    {"id": "d7", "slug": "hall_camera", "name": "Hall Camera", "type": "camera", "availability": "unknown",
     "capabilities": [], "state": {}, "room_id": "r3"},
    {"id": "d8", "slug": "bedside_light", "name": "Bedside Light", "type": "light", "availability": "online",
     "capabilities": ["on_off", "brightness"], "state": {"on": False, "brightness": 25}, "room_id": "r2"},
]

ROOMS: list[dict[str, object]] = [
    {"id": "r1", "slug": "living_room", "name": "Living Room", "device_count": 2},
    {"id": "r2", "slug": "bedroom", "name": "Bedroom", "device_count": 2},
    {"id": "r3", "slug": "kitchen", "name": "Kitchen", "device_count": 3},
    {"id": "r4", "slug": "office", "name": "Office", "device_count": 1},
]

ACTIVITIES: list[dict[str, object]] = [
    {"occurred_at": _ago(2), "kind": "command", "action": "turn_on", "summary": "Ceiling Light turned on", "target": "ceiling_light"},
    {"occurred_at": _ago(14), "kind": "device", "action": "availability", "summary": "Kitchen Plug went offline", "target": "kitchen_plug"},
    {"occurred_at": _ago(37), "kind": "command", "action": "set_brightness", "summary": "Bedside Light set to 25%", "target": "bedside_light"},
    {"occurred_at": _ago(95), "kind": "room", "action": "create", "summary": "Room Office created", "target": "office"},
    {"occurred_at": _ago(180), "kind": "system", "action": "emergency_stop_clear", "summary": "Emergency stop cleared", "target": ""},
]

COMMANDS: list[dict[str, object]] = [
    {"command_id": "c-demo-1", "action": "unlock_door", "status": "awaiting_confirmation",
     "decision_reasons": ["risky action requires confirmation"], "expires_at": _ago(-5), "acked_at": None},
    {"command_id": "c-demo-2", "action": "turn_on", "status": "acknowledged",
     "decision_reasons": [], "expires_at": None, "acked_at": _ago(2)},
    {"command_id": "c-demo-3", "action": "set_brightness", "status": "rejected",
     "decision_reasons": ["device offline"], "expires_at": None, "acked_at": None},
]
