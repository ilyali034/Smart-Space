import pytest

from backend_engine_python.modules.audit.service import ActivityDto, AuditService
from backend_engine_python.modules.devices.dto import CreateDeviceDto, DeviceType
from backend_engine_python.modules.devices.service import DeviceService
from backend_engine_python.modules.rooms.dto import CreateRoomDto
from backend_engine_python.modules.rooms.service import RoomService
from backend_engine_python.shared.auth.principal import Forbidden, Principal

pytestmark = pytest.mark.usefixtures("db")


async def test_activity_timeline(
    db,
    admin: Principal,
    viewer: Principal,
    room_service: RoomService,
    service: DeviceService,
) -> None:
    audit = AuditService(db)
    room = await room_service.create(admin, CreateRoomDto(slug="office", name="Office"))
    await service.create(
        admin,
        CreateDeviceDto(slug="office_lamp", name="Lamp", type=DeviceType.SMART_LIGHT, room_id=room.id),
    )

    activities = await audit.list_activities(admin)
    assert len(activities) == 2
    assert all(isinstance(item, ActivityDto) for item in activities)
    assert activities[0].kind in {"device", "room"}

    assert len(await audit.list_activities(admin, kind="device")) == 1
    assert len(await audit.list_activities(admin, action="room.create")) == 1

    with pytest.raises(Forbidden):
        await audit.list_activities(viewer)
