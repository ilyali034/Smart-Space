from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend_engine.modules.audit.entity import AuditLogEntity
from backend_engine.shared.auth.principal import Permission, Principal, require


class AuditEntryDto(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    occurred_at: datetime
    actor: str
    action: str
    target: str
    correlation_id: UUID | None
    details: dict[str, object]


class AuditService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = session_factory

    async def list_commands(
        self,
        actor: Principal,
        *,
        action: str | None = None,
        target: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditEntryDto]:
        require(actor, Permission.AUDIT_READ)
        stmt = select(AuditLogEntity).order_by(AuditLogEntity.occurred_at.desc())
        if action:
            stmt = stmt.where(AuditLogEntity.action == action)
        if target:
            stmt = stmt.where(AuditLogEntity.target == target)
        stmt = stmt.limit(max(1, min(limit, 500))).offset(max(0, offset))
        async with self._factory() as session:
            rows = (await session.execute(stmt)).scalars().all()
        return [AuditEntryDto.model_validate(r) for r in rows]
