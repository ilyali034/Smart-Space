from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from backend_engine_python.modules.commands.dto import AckCommandDto, CommandDto, SubmitCommandDto
from backend_engine_python.modules.commands.entity import CommandStatus
from backend_engine_python.modules.commands.service import CommandService
from backend_engine_python.shared.auth.deps import get_principal
from backend_engine_python.shared.auth.principal import Principal

router = APIRouter(tags=["commands"])


def get_command_service(request: Request) -> CommandService:
    service: CommandService = request.app.state.command_service
    return service


@router.post("/devices/{slug}/command", response_model=CommandDto, status_code=201)
async def submit_command(
    slug: str,
    dto: SubmitCommandDto,
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> CommandDto:
    return await service.submit(actor, slug, dto)


@router.get("/commands", response_model=list[CommandDto])
async def list_commands(
    status: CommandStatus | None = None,
    device: str | None = Query(None, description="device slug"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> list[CommandDto]:
    return await service.list_commands(actor, status=status, device_slug=device, limit=limit, offset=offset)


@router.get("/commands/{command_id}", response_model=CommandDto)
async def get_command(
    command_id: UUID,
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> CommandDto:
    return await service.get(actor, command_id)


@router.post("/commands/{command_id}/confirm", response_model=CommandDto)
async def confirm_command(
    command_id: UUID,
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> CommandDto:
    return await service.confirm(actor, command_id)


@router.post("/commands/{command_id}/reject", response_model=CommandDto)
async def reject_command(
    command_id: UUID,
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> CommandDto:
    return await service.reject(actor, command_id)


@router.post("/commands/{command_id}/ack", response_model=CommandDto)
async def ack_command(
    command_id: UUID,
    dto: AckCommandDto,
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> CommandDto:
    return await service.on_ack(actor, command_id, dto.ok, device_id=dto.device_id)


@router.post(
    "/system/emergency-stop",
    status_code=204,
    description=(
        "Software command lockout: rejects new commands and cancels pending confirmations. "
        "It does not physically stop devices or interrupt actions already executing."
    ),
)
async def activate_emergency_stop(
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> None:
    await service.emergency_stop(actor)


@router.post("/system/emergency-stop/clear", status_code=204)
async def clear_emergency_stop(
    actor: Principal = Depends(get_principal),
    service: CommandService = Depends(get_command_service),
) -> None:
    await service.clear_emergency_stop(actor)
