from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from backend_engine_python.modules.rooms.dto import CreateRoomDto, RoomDto, UpdateRoomDto
from backend_engine_python.modules.rooms.service import RoomService
from backend_engine_python.shared.auth.deps import get_principal
from backend_engine_python.shared.auth.principal import Principal

router = APIRouter(prefix="/rooms", tags=["rooms"])


def get_room_service(request: Request) -> RoomService:
    service: RoomService = request.app.state.room_service
    return service


@router.post("", response_model=RoomDto, status_code=201)
async def create_room(dto: CreateRoomDto, actor: Principal = Depends(get_principal), service: RoomService = Depends(get_room_service)) -> RoomDto:
    return await service.create(actor, dto)


@router.get("", response_model=list[RoomDto])
async def list_rooms(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), actor: Principal = Depends(get_principal), service: RoomService = Depends(get_room_service)) -> list[RoomDto]:
    return await service.list_rooms(actor, limit=limit, offset=offset)


@router.get("/{room_id}", response_model=RoomDto)
async def get_room(room_id: UUID, actor: Principal = Depends(get_principal), service: RoomService = Depends(get_room_service)) -> RoomDto:
    return await service.get(actor, room_id)


@router.put("/{room_id}", response_model=RoomDto)
async def update_room(room_id: UUID, dto: UpdateRoomDto, actor: Principal = Depends(get_principal), service: RoomService = Depends(get_room_service)) -> RoomDto:
    return await service.update(actor, room_id, dto)


@router.delete("/{room_id}", status_code=204)
async def delete_room(room_id: UUID, actor: Principal = Depends(get_principal), service: RoomService = Depends(get_room_service)) -> None:
    await service.delete(actor, room_id)
