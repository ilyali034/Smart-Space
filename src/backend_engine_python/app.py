import asyncio
import logging
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from backend_engine_python.api.errors import register_error_handlers
from backend_engine_python.api.v1 import router as v1_router
from backend_engine_python.modules.assistant.config import EngineConfig
from backend_engine_python.modules.audit.service import AuditService
from backend_engine_python.modules.commands.dispatcher import MqttCommandDispatcher
from backend_engine_python.modules.commands.maintenance import run_maintenance
from backend_engine_python.modules.commands.service import CommandService
from backend_engine_python.modules.commands.uow import CommandsUnitOfWork
from backend_engine_python.modules.devices.service import DeviceService
from backend_engine_python.modules.devices.uow import DevicesUnitOfWork
from backend_engine_python.modules.rooms.service import RoomService
from backend_engine_python.modules.rooms.uow import RoomsUnitOfWork
from backend_engine_python.shared.auth.tokens import TokenVerifier
from backend_engine_python.shared.config import Settings
from backend_engine_python.shared.events.bus import EventBus
from backend_engine_python.shared.logging import configure_logging, request_id_var
from backend_engine_python.shared.storage.database import create_engine, create_session_factory

log = logging.getLogger(__name__)

VERSION = "1.0.0"


def create_app(settings: Settings | None = None) -> FastAPI:
    """Run with: uvicorn backend_engine.app:create_app --factory"""
    cfg = settings or Settings.from_env()
    configure_logging(cfg.log_level, json_logs=cfg.log_json)
    if cfg.is_production:
        cfg.validate_for_production()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(cfg)
        session_factory = create_session_factory(engine)
        bus = EventBus()

        app.state.engine = engine
        app.state.session_factory = session_factory
        app.state.bus = bus
        app.state.token_verifier = TokenVerifier(session_factory)
        app.state.audit_service = AuditService(session_factory)
        app.state.device_service = DeviceService(lambda: DevicesUnitOfWork(session_factory, bus))
        app.state.room_service = RoomService(lambda: RoomsUnitOfWork(session_factory, bus))
        app.state.command_dispatcher = MqttCommandDispatcher(
            hostname=cfg.mqtt_host,
            port=cfg.mqtt_port,
            username=cfg.mqtt_username,
            password=cfg.mqtt_password,
            topic_prefix=cfg.mqtt_topic_prefix,
            tls=cfg.mqtt_tls,
            keepalive=cfg.mqtt_keepalive,
        )
        app.state.command_service = CommandService(
            lambda: CommandsUnitOfWork(session_factory, bus),
            app.state.command_dispatcher,
            rate_limit=cfg.command_rate_limit,
        )

        llm_http: httpx.AsyncClient | None = None
        if cfg.assistant_enabled:
            from backend_engine_python.api.v1.assistant import router as assistant_router
            from backend_engine_python.modules.assistant.service import AssistantService

            engine_cfg = EngineConfig.from_settings(cfg)
            llm_http = httpx.AsyncClient(
                base_url=cfg.ollama_url, timeout=httpx.Timeout(cfg.ollama_timeout, connect=5.0)
            )
            assistant = AssistantService(
                app.state.device_service, app.state.command_service, engine_cfg, llm_http
            )
            try:  # a missing model must not take the whole backend down: the assistant answers 503 until fixed
                await assistant.check()
                log.info("assistant enabled: model %s at %s", cfg.ollama_model, cfg.ollama_url)
            except Exception as exc:
                log.warning("assistant enabled but Ollama is not ready yet: %s", exc)
            app.state.assistant_service = assistant
            app.include_router(assistant_router, prefix="/api/v1")
        else:
            app.state.assistant_service = None

        await bus.start()
        maintenance = asyncio.create_task(
            run_maintenance(
                app.state.command_service, interval=cfg.maintenance_interval, ack_timeout=cfg.ack_timeout
            ),
            name="command-maintenance",
        )
        try:
            yield
        finally:
            maintenance.cancel()
            with suppress(asyncio.CancelledError):
                await maintenance
            if llm_http is not None:
                await llm_http.aclose()
            await bus.stop()
            await engine.dispose()

    app = FastAPI(
        title="Smart Space",
        version=VERSION,
        lifespan=lifespan,
        docs_url=None if cfg.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if cfg.is_production else "/openapi.json",
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        token = request_id_var.set(rid)
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["x-request-id"] = rid
        response.headers["x-content-type-options"] = "nosniff"
        return response

    if cfg.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(cfg.cors_origins),
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
            max_age=600,
        )

    register_error_handlers(app)
    app.include_router(v1_router)
    return app
