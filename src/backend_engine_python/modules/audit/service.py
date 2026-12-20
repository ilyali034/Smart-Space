from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend_engine_python.modules.audit.entity import AuditLogEntity
from backend_engine_python.shared.auth.principal import Permission, Principal, require


class AuditEntryDto(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    occurred_at: datetime
    actor: str
    action: str
    target: str
    correlation_id: UUID | None
    details: dict[str, object]


class ActivityDto(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: UUID
    occurred_at: datetime
    kind: str
    action: str
    actor: str
    target: str
    summary: str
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

    async def list_activities(
        self,
        actor: Principal,
        *,
        action: str | None = None,
        target: str | None = None,
        kind: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ActivityDto]:
        require(actor, Permission.AUDIT_READ)
        stmt = select(AuditLogEntity).order_by(AuditLogEntity.occurred_at.desc())
        if action:
            stmt = stmt.where(AuditLogEntity.action == action)
        if target:
            stmt = stmt.where(AuditLogEntity.target == target)
        if kind:
            stmt = stmt.where(AuditLogEntity.action.like(f"{kind}.%"))
        stmt = stmt.limit(max(1, min(limit, 500))).offset(max(0, offset))
        async with self._factory() as session:
            rows = (await session.execute(stmt)).scalars().all()

        activities: list[ActivityDto] = []
        for row in rows:
            action_kind = row.action.split(".", 1)[0]
            summary = f"{row.action} on {row.target}"
            if isinstance(row.details, dict):
                status = row.details.get("status")
                if status:
                    summary = f"{row.action}: {status}"
            activities.append(ActivityDto(
                id=row.id,
                occurred_at=row.occurred_at,
                kind=action_kind,
                action=row.action,
                actor=row.actor,
                target=row.target,
                summary=summary,
                correlation_id=row.correlation_id,
                details=row.details,
            ))
        return activities
