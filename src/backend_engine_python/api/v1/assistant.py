from fastapi import APIRouter, Depends, Request

from backend_engine_python.modules.assistant.dto import AssistantRequestDto, AssistantResponseDto
from backend_engine_python.modules.assistant.service import AssistantService
from backend_engine_python.shared.auth.deps import get_principal
from backend_engine_python.shared.auth.principal import Principal

# Registered only when ASSISTANT_ENABLED=true (see app.py).
router = APIRouter(prefix="/assistant", tags=["assistant"])


def get_assistant_service(request: Request) -> AssistantService:
    service: AssistantService = request.app.state.assistant_service
    return service


@router.post("/respond", response_model=AssistantResponseDto)
async def respond(
    dto: AssistantRequestDto,
    actor: Principal = Depends(get_principal),
    service: AssistantService = Depends(get_assistant_service),
) -> AssistantResponseDto:
    return await service.respond(actor, dto)


@router.post("/sessions/reset", status_code=204)
async def reset_session(
    dto: AssistantRequestDto,
    actor: Principal = Depends(get_principal),
    service: AssistantService = Depends(get_assistant_service),
) -> None:
    service.reset_session(actor, dto.session_id)
