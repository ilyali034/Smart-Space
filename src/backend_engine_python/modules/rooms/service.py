from collections.abc import Callable
from uuid import UUID

from backend_engine_python.modules.rooms.dto import CreateRoomDto, RoomDto, UpdateRoomDto
from backend_engine_python.modules.rooms.entity import RoomEntity
from backend_engine_python.modules.rooms.exceptions import RoomNotFound
from backend_engine_python.modules.rooms.uow import RoomsUnitOfWork
from backend_engine_python.shared.auth.principal import Permission, Principal, require

UowFactory = Callable[[], RoomsUnitOfWork]


class RoomService:
    def __init__(self, uow_factory: UowFactory) -> None:
        self._uow = uow_factory

    async def create(self, actor: Principal, dto: CreateRoomDto, *, correlation_id: UUID | None = None) -> RoomDto:
        require(actor, Permission.ROOM_WRITE)
        entity = RoomEntity(slug=dto.slug, name=dto.name)
        async with self._uow() as uow:
            await uow.rooms.add(entity)
            await uow.audit.record(
                actor=actor.id,
                action="room.create",
                target=str(entity.id),
                correlation_id=correlation_id,
                details={"slug": dto.slug, "name": dto.name},
            )
            return RoomDto.model_validate(entity)

    async def get(self, actor: Principal, room_id: UUID) -> RoomDto:
        require(actor, Permission.ROOM_READ)
        async with self._uow() as uow:
            entity = await uow.rooms.get(room_id)
            if entity is None:
                raise RoomNotFound(room_id)
            return RoomDto.model_validate(entity)

    async def list_rooms(self, actor: Principal, *, limit: int = 100, offset: int = 0) -> list[RoomDto]:
        require(actor, Permission.ROOM_READ)
        async with self._uow() as uow:
            rows = await uow.rooms.list_rooms(limit=limit, offset=offset)
            return [RoomDto.model_validate(row) for row in rows]

    async def update(self, actor: Principal, room_id: UUID, dto: UpdateRoomDto, *, correlation_id: UUID | None = None) -> RoomDto:
        require(actor, Permission.ROOM_WRITE)
        async with self._uow() as uow:
            entity = await uow.rooms.get(room_id, lock=True)
            if entity is None:
                raise RoomNotFound(room_id)
            entity.name = dto.name
            await uow.audit.record(
                actor=actor.id,
                action="room.update",
                target=str(room_id),
                correlation_id=correlation_id,
                details={"name": dto.name},
            )
            return RoomDto.model_validate(entity)

    async def delete(self, actor: Principal, room_id: UUID, *, correlation_id: UUID | None = None) -> None:
        require(actor, Permission.ROOM_DELETE)
        async with self._uow() as uow:
            entity = await uow.rooms.get(room_id, lock=True)
            if entity is None:
                raise RoomNotFound(room_id)
            await uow.rooms.delete(room_id)
            await uow.audit.record(
                actor=actor.id,
                action="room.delete",
                target=str(room_id),
                correlation_id=correlation_id,
                details={"slug": entity.slug},
            )
