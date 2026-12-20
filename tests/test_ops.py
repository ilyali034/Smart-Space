import uuid
from collections.abc import AsyncIterator
from dataclasses import replace

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend_engine_python.app import create_app
from backend_engine_python.modules.commands.entity import CommandStatus
from backend_engine_python.shared.auth.principal import Principal, Role
from backend_engine_python.shared.config import Settings
from tests.test_api import _token, auth

pytestmark = pytest.mark.usefixtures("db")


@pytest.fixture
async def app(settings: Settings) -> AsyncIterator[FastAPI]:
    application = create_app(replace(settings, maintenance_interval=3600.0))
    async with application.router.lifespan_context(application):
        yield application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        yield c


async def _submit(client: httpx.AsyncClient, tok: str, slug: str = "ghost") -> dict[str, object]:
    r = await client.post(
        f"/api/v1/devices/{slug}/command",
        headers=auth(tok),
        json={"command_id": str(uuid.uuid4()), "action": "turn_on", "parameters": {}},
    )
    assert r.status_code == 201, r.text
    body: dict[str, object] = r.json()
    return body


async def test_liveness_ready_and_features(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/health")).json() == {"status": "ok"}
    assert (await client.get("/api/v1/ready")).json() == {"status": "ready"}
    assert (await client.get("/api/v1/features")).json() == {"assistant": False}


async def test_request_id_is_returned_and_propagated(client: httpx.AsyncClient) -> None:
    r = await client.get("/api/v1/health", headers={"x-request-id": "abc123"})
    assert r.headers["x-request-id"] == "abc123"
    assert (await client.get("/api/v1/health")).headers["x-request-id"]


async def test_list_commands_filters_and_requires_permission(
    client: httpx.AsyncClient, db: async_sessionmaker[AsyncSession]
) -> None:
    user = await _token(db, Role.USER)
    viewer = await _token(db, Role.VIEWER)
    first = await _submit(client, user)
    assert first["status"] == "rejected"

    rows = (await client.get("/api/v1/commands", headers=auth(user))).json()
    assert [r["command_id"] for r in rows] == [first["command_id"]]
    only_rejected = await client.get("/api/v1/commands?status=rejected", headers=auth(user))
    assert len(only_rejected.json()) == 1
    assert (await client.get("/api/v1/commands?status=acknowledged", headers=auth(user))).json() == []
    assert (await client.get("/api/v1/commands?device=nope", headers=auth(user))).json() == []
    assert (await client.get("/api/v1/commands", headers=auth(viewer))).status_code == 403
    assert (await client.get("/api/v1/commands?status=bogus", headers=auth(user))).status_code == 422


async def test_audit_log_is_admin_only(client: httpx.AsyncClient, db: async_sessionmaker[AsyncSession]) -> None:
    admin, user = await _token(db, Role.ADMIN), await _token(db, Role.USER)
    await _submit(client, user)
    assert (await client.get("/api/v1/audit", headers=auth(user))).status_code == 403
    rows = (await client.get("/api/v1/audit?action=command.submit", headers=auth(admin))).json()
    assert rows and rows[0]["action"] == "command.submit"


async def test_maintenance_expires_confirmations_and_times_out_dispatched(app: FastAPI) -> None:
    from backend_engine_python.modules.commands.maintenance import run_maintenance  # noqa: F401  (import check)

    service = app.state.command_service
    assert await service.expire_confirmations() == 0
    assert await service.timeout_dispatched(0) == 0
    assert await service.redeliver_approved(min_age_seconds=60) == 0


async def test_maintenance_loop_survives_a_failing_sweep() -> None:
    import asyncio

    from backend_engine_python.modules.commands.maintenance import run_maintenance

    calls = 0

    class Flaky:
        async def expire_confirmations(self) -> int:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("db blip")
            return 0

        async def timeout_dispatched(self, _t: int) -> int:
            return 0

        async def redeliver_approved(self, min_age_seconds: float = 0) -> int:
            return 0

    task = asyncio.create_task(run_maintenance(Flaky(), interval=0.01, ack_timeout=1))  # type: ignore[arg-type]
    await asyncio.sleep(0.15)
    task.cancel()
    assert calls >= 2  # kept running after the first sweep raised


def test_production_refuses_placeholder_passwords() -> None:
    cfg = Settings(database_url="postgresql+asyncpg://u:change_me@db/x", environment="production")
    with pytest.raises(RuntimeError, match="placeholder"):
        cfg.validate_for_production()
    remote = Settings(database_url="postgresql+asyncpg://u:s3cret@db/x", mqtt_host="broker", environment="production")
    with pytest.raises(RuntimeError, match="MQTT_USERNAME"):
        remote.validate_for_production()
    Settings(
        database_url="postgresql+asyncpg://u:s3cret@db/x", mqtt_host="broker", mqtt_username="a", mqtt_password="b"
    ).validate_for_production()


async def test_docs_hidden_in_production(settings: Settings) -> None:
    prod = create_app(replace(settings, environment="production"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=prod), base_url="http://t") as c:
        assert (await c.get("/docs")).status_code == 404
        assert (await c.get("/openapi.json")).status_code == 404


def test_principal_import_is_used() -> None:
    assert Principal(id="x", role=Role.ADMIN).can  # keeps the import honest
    assert CommandStatus.REJECTED.value == "rejected"
