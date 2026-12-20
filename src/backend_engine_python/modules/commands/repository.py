from datetime import datetime
from typing import Protocol, Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend_engine_python.modules.commands.entity import CommandEntity, CommandStatus, SystemStateEntity


class CommandRepository(Protocol):
    async def get_by_command_id(self, command_id: UUID, *, lock: bool = False) -> CommandEntity | None: ...
    async def get_by_id(self, command_id: UUID, *, lock: bool = False) -> CommandEntity | None: ...
    async def add(self, entity: CommandEntity) -> CommandEntity: ...
    async def recent_count(self, device_id: UUID, since: datetime) -> int: ...
    async def active_conflicts(self, device_id: UUID, action: str) -> Sequence[CommandEntity]: ...
    async def system_state(self) -> SystemStateEntity: ...
    async def awaiting_confirmation(self) -> Sequence[CommandEntity]: ...
    async def approved(self, older_than: datetime | None = None) -> Sequence[CommandEntity]: ...
    async def dispatched_before(self, since: datetime) -> Sequence[CommandEntity]: ...
    async def list_commands(
        self,
        *,
        status: CommandStatus | None = None,
        device_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[CommandEntity]: ...


class SqlAlchemyCommandRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_command_id(self, command_id: UUID, *, lock: bool = False) -> CommandEntity | None:
        stmt = select(CommandEntity).where(CommandEntity.command_id == command_id)
        if lock:
            stmt = stmt.with_for_update()
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_by_id(self, command_id: UUID, *, lock: bool = False) -> CommandEntity | None:
        return await self.get_by_command_id(command_id, lock=lock)

    async def add(self, entity: CommandEntity) -> CommandEntity:
        self._session.add(entity)
        await self._session.flush()
        return entity

    async def recent_count(self, device_id: UUID, since: datetime) -> int:
        stmt = select(func.count()).select_from(CommandEntity).where(
            CommandEntity.device_id == device_id,
            CommandEntity.created_at >= since,
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def active_conflicts(self, device_id: UUID, action: str) -> Sequence[CommandEntity]:
        opposite = "turn_off" if action == "turn_on" else "turn_on" if action == "turn_off" else ""
        if not opposite:
            return ()
        stmt = select(CommandEntity).where(
            CommandEntity.device_id == device_id,
            CommandEntity.action == opposite,
            CommandEntity.status.in_((
                CommandStatus.PENDING,
                CommandStatus.APPROVED,
                CommandStatus.AWAITING_CONFIRMATION,
                CommandStatus.DISPATCHED,
            )),
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def awaiting_confirmation(self) -> Sequence[CommandEntity]:
        stmt = (
            select(CommandEntity)
            .where(CommandEntity.status == CommandStatus.AWAITING_CONFIRMATION)
            .with_for_update(skip_locked=True)
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def approved(self, older_than: datetime | None = None) -> Sequence[CommandEntity]:
        stmt = select(CommandEntity).where(CommandEntity.status == CommandStatus.APPROVED)
        if older_than is not None:
            stmt = stmt.where(CommandEntity.updated_at < older_than)
        return (await self._session.execute(stmt)).scalars().all()

    async def dispatched_before(self, since: datetime) -> Sequence[CommandEntity]:
        stmt = select(CommandEntity).where(
            CommandEntity.status == CommandStatus.DISPATCHED,
            CommandEntity.dispatched_at.is_not(None),
            CommandEntity.dispatched_at < since,
        ).with_for_update(skip_locked=True)
        return (await self._session.execute(stmt)).scalars().all()

    async def list_commands(
        self,
        *,
        status: CommandStatus | None = None,
        device_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[CommandEntity]:
        stmt = select(CommandEntity).order_by(CommandEntity.created_at.desc())
        if status is not None:
            stmt = stmt.where(CommandEntity.status == status)
        if device_id is not None:
            stmt = stmt.where(CommandEntity.device_id == device_id)
        stmt = stmt.limit(max(1, min(limit, 500))).offset(max(0, offset))
        return (await self._session.execute(stmt)).scalars().all()

    async def system_state(self) -> SystemStateEntity:
        state = await self._session.get(SystemStateEntity, "global")
        if state is None:
            state = SystemStateEntity(id="global", emergency_stop=False)
            self._session.add(state)
            await self._session.flush()
        return state
