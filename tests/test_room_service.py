import pytest
from sqlalchemy import select

from backend_engine_python.modules.devices.dto import CreateDeviceDto, DeviceType
from backend_engine_python.modules.devices.service import DeviceService
from backend_engine_python.modules.rooms.dto import CreateRoomDto, UpdateRoomDto
from backend_engine_python.modules.rooms.entity import RoomEntity
from backend_engine_python.modules.rooms.exceptions import RoomAlreadyExists, RoomNotFound
from backend_engine_python.modules.rooms.service import RoomService
from backend_engine_python.shared.auth.principal import Forbidden, Principal

pytestmark = pytest.mark.usefixtures("db")


async def test_room_crud(room_service: RoomService, admin: Principal) -> None:
    room = await room_service.create(admin, CreateRoomDto(slug="living_room", name="Living Room"))
    assert room.slug == "living_room"
    assert (await room_service.get(admin, room.id)).name == "Living Room"

    updated = await room_service.update(admin, room.id, UpdateRoomDto(name="Living"))
    assert updated.name == "Living"
    assert len(await room_service.list_rooms(admin)) == 1

    await room_service.delete(admin, room.id)
    with pytest.raises(RoomNotFound):
        await room_service.get(admin, room.id)


async def test_duplicate_room_slug(room_service: RoomService, admin: Principal) -> None:
    dto = CreateRoomDto(slug="kitchen", name="Kitchen")
    await room_service.create(admin, dto)
    with pytest.raises(RoomAlreadyExists):
        await room_service.create(admin, dto)


async def test_room_permissions(room_service: RoomService, viewer: Principal) -> None:
    await room_service.list_rooms(viewer)
    with pytest.raises(Forbidden):
        await room_service.create(viewer, CreateRoomDto(slug="garage", name="Garage"))


async def test_device_requires_existing_room(
    room_service: RoomService,
    service: DeviceService,
    admin: Principal,
    db,
) -> None:
    room = await room_service.create(admin, CreateRoomDto(slug="bedroom", name="Bedroom"))
    dto = CreateDeviceDto(slug="bedroom_lamp", name="Lamp", type=DeviceType.SMART_LIGHT, room_id=room.id)
    device = await service.create(admin, dto)
    assert device.room_id == room.id

    missing_id = room.id
    await room_service.delete(admin, room.id)
    async with db() as session:
        row = await session.get(RoomEntity, missing_id)
        assert row is None


async def test_device_rejects_unknown_room(service: DeviceService, admin: Principal) -> None:
    from uuid import uuid4

    dto = CreateDeviceDto(slug="unknown_room_lamp", name="Lamp", type=DeviceType.SMART_LIGHT, room_id=uuid4())
    with pytest.raises(RoomNotFound):
        await service.create(admin, dto)
