from fastapi import APIRouter

from backend_engine_python.api.v1 import audit, commands, devices, health, rooms

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(devices.router)
router.include_router(commands.router)
router.include_router(audit.router)
router.include_router(rooms.router)
