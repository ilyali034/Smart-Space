from fastapi import APIRouter, Depends, Query, Request

from backend_engine_python.modules.audit.service import ActivityDto, AuditEntryDto, AuditService
from backend_engine_python.shared.auth.deps import get_principal
from backend_engine_python.shared.auth.principal import Principal

router = APIRouter(tags=["audit"])


def get_audit_service(request: Request) -> AuditService:
    service: AuditService = request.app.state.audit_service
    return service


@router.get("/audit", response_model=list[AuditEntryDto])
async def list_audit(
    action: str | None = None,
    target: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    actor: Principal = Depends(get_principal),
    service: AuditService = Depends(get_audit_service),
) -> list[AuditEntryDto]:
    return await service.list_commands(actor, action=action, target=target, limit=limit, offset=offset)


@router.get("/activities", response_model=list[ActivityDto])
async def list_activities(
    action: str | None = None,
    target: str | None = None,
    kind: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    actor: Principal = Depends(get_principal),
    service: AuditService = Depends(get_audit_service),
) -> list[ActivityDto]:
    return await service.list_activities(actor, action=action, target=target, kind=kind, limit=limit, offset=offset)
