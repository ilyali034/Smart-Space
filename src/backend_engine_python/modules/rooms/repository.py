from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend_engine_python.modules.devices.entity import DeviceEntity
from backend_engine_python.modules.rooms.entity import RoomEntity
from backend_engine_python.modules.rooms.exceptions import RoomAlreadyExists, RoomRepositoryError


class SqlAlchemyRoomRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, room_id: UUID, *, lock: bool = False) -> RoomEntity | None:
        return await self._session.get(RoomEntity, room_id, with_for_update=lock)

    async def get_by_slug(self, slug: str, *, lock: bool = False) -> RoomEntity | None:
        stmt = select(RoomEntity).where(RoomEntity.slug == slug)
        if lock:
            stmt = stmt.with_for_update()
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_rooms(self, *, limit: int = 100, offset: int = 0) -> Sequence[RoomEntity]:
        stmt = select(RoomEntity).order_by(RoomEntity.slug).limit(max(1, min(limit, 500))).offset(max(0, offset))
        return (await self._session.execute(stmt)).scalars().all()

    async def add(self, entity: RoomEntity) -> RoomEntity:
        try:
            async with self._session.begin_nested():
                self._session.add(entity)
                await self._session.flush()
        except IntegrityError as exc:
            if "uq_room_slug" in str(exc.orig):
                raise RoomAlreadyExists(entity.slug) from exc
            raise RoomRepositoryError("room insert failed") from exc
        except SQLAlchemyError as exc:
            raise RoomRepositoryError("room insert failed") from exc
        return entity

    async def delete(self, room_id: UUID) -> bool:
        await self._session.execute(update(DeviceEntity).where(DeviceEntity.room_id == room_id).values(room_id=None))
        result = await self._session.execute(delete(RoomEntity).where(RoomEntity.id == room_id))
        return bool(result.rowcount > 0)  # type: ignore[attr-defined]
