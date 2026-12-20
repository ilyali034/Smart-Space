import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend_engine_python.modules.assistant.types import OllamaError, OllamaErrorKind
from backend_engine_python.modules.commands.entity import InvalidStatusTransition
from backend_engine_python.modules.commands.exceptions import CommandConflict, CommandNotFound, HumanConfirmationRequired
from backend_engine_python.modules.devices.exceptions import DeviceAlreadyExists, DeviceDisabled, DeviceNotFound
from backend_engine_python.modules.rooms.exceptions import RoomAlreadyExists, RoomNotFound
from backend_engine_python.shared.auth.principal import Forbidden, Unauthenticated

log = logging.getLogger(__name__)

_STATUS: dict[type[Exception], int] = {
    DeviceNotFound: 404,
    DeviceAlreadyExists: 409,
    DeviceDisabled: 409,
    RoomNotFound: 404,
    RoomAlreadyExists: 409,
    Forbidden: 403,
    Unauthenticated: 401,
    CommandConflict: 409,
    CommandNotFound: 404,
    HumanConfirmationRequired: 403,
    InvalidStatusTransition: 409,
}


def _make_handler(status: int) -> Callable[[Request, Exception], Awaitable[JSONResponse]]:
    async def handler(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=status)

    return handler


_OLLAMA_STATUS = {
    OllamaErrorKind.TIMEOUT: 504,
    OllamaErrorKind.UNREACHABLE: 503,
    OllamaErrorKind.MODEL_NOT_FOUND: 503,
    OllamaErrorKind.NO_TOOLS_SUPPORT: 503,
}


async def _ollama_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, OllamaError)
    return JSONResponse({"detail": exc.message}, status_code=_OLLAMA_STATUS.get(exc.kind, 502))


async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "internal server error"}, status_code=500)


def register_error_handlers(app: FastAPI) -> None:
    for exc_type, status in _STATUS.items():
        app.add_exception_handler(exc_type, _make_handler(status))
    app.add_exception_handler(OllamaError, _ollama_handler)
    app.add_exception_handler(Exception, _unhandled)
