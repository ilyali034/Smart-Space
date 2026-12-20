import uuid
from collections.abc import AsyncIterator, Callable
from dataclasses import replace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from backend_engine_python.app import create_app
from backend_engine_python.modules.assistant.service import OllamaEngine, SmartSpaceClient, ToolExecutor
from backend_engine_python.modules.assistant.types import ChatMessage, ToolCall
from backend_engine_python.shared.config import Settings
from tests.test_api import _token, auth


class FakeLLM:
    """Plays a script: one ChatMessage per model turn."""

    def __init__(self, *turns: ChatMessage) -> None:
        self._turns = list(turns)
        self.seen: list[list[dict[str, Any]]] = []

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        *,
        on_token: Callable[[str], None] | None = None,
    ) -> ChatMessage:
        self.seen.append(list(messages))
        return self._turns.pop(0)


class FakeApi:
    def __init__(self, status: str = "acknowledged") -> None:
        self.status = status
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def list_devices(self, limit: int = 60) -> list[dict[str, Any]]:
        return [{"slug": "lamp", "name": "Lamp", "type": "smart_light", "availability": "online",
                 "capabilities": ["on_off"], "state": {"power": False}}]

    async def execute_command(self, slug: str, action: str, parameters: dict[str, Any], *, ack_wait: float) -> dict[str, Any]:
        self.calls.append((slug, action, parameters))
        return {"ok": True, "executed": self.status == "acknowledged", "status": self.status, "reasons": [],
                "command_id": str(uuid.uuid4()), "slug": slug, "action": action, "parameters": parameters}


def call(name: str = "execute_command", **args: Any) -> ChatMessage:
    return ChatMessage(tool_calls=[ToolCall(name, args)])


def engine(llm: FakeLLM, api: FakeApi, **kw: Any) -> OllamaEngine:
    ex = ToolExecutor(api, ack_wait=0.1, max_commands=kw.pop("max_commands", 3))  # type: ignore[arg-type]
    return OllamaEngine(llm, api, executor=ex, **kw)  # type: ignore[arg-type]


async def test_command_then_answer() -> None:
    api = FakeApi()
    llm = FakeLLM(call(slug="lamp", action="turn_on"), ChatMessage(content="Свет включён"))
    out = await engine(llm, api).respond("включи свет")
    assert api.calls == [("lamp", "turn_on", {})]
    assert out.text == "Свет включён" and out.steps == 2
    assert out.commands[0].slug == "lamp" and out.commands[0].status == "acknowledged"
    assert "lamp" in llm.seen[0][0]["content"]  # device list is in the system prompt


async def test_risky_command_is_reported_for_human_confirmation() -> None:
    api = FakeApi(status="awaiting_confirmation")
    llm = FakeLLM(call(slug="relay", action="turn_on"), ChatMessage(content="Нужно подтверждение"))
    out = await engine(llm, api).respond("включи реле")
    assert out.pending_confirmation == [out.commands[0].command_id]


async def test_model_cannot_confirm_commands() -> None:
    api = FakeApi()
    llm = FakeLLM(call("confirm_command", command_id=str(uuid.uuid4())), ChatMessage(content="не могу"))
    out = await engine(llm, api).respond("подтверди")
    assert api.calls == [] and out.commands == []
    tool_msg = [m for m in llm.seen[1] if m["role"] == "tool"][0]
    assert "unknown_tool" in tool_msg["content"]


async def test_bad_arguments_and_command_cap() -> None:
    api = FakeApi()
    llm = FakeLLM(
        ChatMessage(tool_calls=[ToolCall("execute_command", {}, "arguments are not valid JSON")]),
        ChatMessage(tool_calls=[ToolCall("execute_command", {"slug": 5, "action": "turn_on"})]),
        ChatMessage(tool_calls=[ToolCall("execute_command", {"slug": "a", "action": "turn_on"})] * 3),
        ChatMessage(content="готово"),
    )
    out = await engine(llm, api, max_commands=2, max_steps=5).respond("x")
    assert len(api.calls) == 2  # the third call in one turn is refused
    assert out.text == "готово"


async def test_history_is_kept_and_trimmed() -> None:
    api = FakeApi()
    eng = engine(FakeLLM(*[ChatMessage(content=f"a{i}") for i in range(5)]), api, history_turns=2)
    for i in range(5):
        await eng.respond(f"q{i}")
    assert [m["content"] for m in eng._history] == ["q3", "a3", "q4", "a4"]


async def test_smart_space_client_uses_ai_source_and_never_self_confirms(
    db: Any, settings: Settings
) -> None:
    from backend_engine_python.modules.commands.dispatcher import CommandDispatcher
    from backend_engine_python.modules.commands.service import CommandService
    from backend_engine_python.modules.commands.uow import CommandsUnitOfWork
    from backend_engine_python.modules.devices.service import DeviceService
    from backend_engine_python.modules.devices.uow import DevicesUnitOfWork
    from backend_engine_python.shared.auth.principal import Principal, Role
    from backend_engine_python.shared.events.bus import EventBus

    class Sink:
        async def dispatch(self, command: Any) -> None:
            return None

    bus = EventBus()
    commands = CommandService(lambda: CommandsUnitOfWork(db, bus), Sink())  # type: ignore[arg-type]
    devices = DeviceService(lambda: DevicesUnitOfWork(db, bus))
    admin = Principal(id="u1", role=Role.ADMIN)
    result = await SmartSpaceClient(devices, commands, admin).execute_command("ghost", "turn_on", {}, ack_wait=0.1)
    assert result["status"] == "rejected" and "device_not_found" in result["reasons"]
    stored = await commands.list_commands(admin)
    assert stored[0].source.value == "ai"
    _ = CommandDispatcher  # protocol import check


@pytest.fixture
async def enabled_app(settings: Settings) -> AsyncIterator[FastAPI]:
    # Ollama points at a closed port: the backend must still start and the assistant must answer 503.
    cfg = replace(settings, assistant_enabled=True, ollama_url="http://127.0.0.1:9", ollama_timeout=2.0,
                  maintenance_interval=3600.0)
    app = create_app(cfg)
    async with app.router.lifespan_context(app):
        yield app


@pytest.mark.usefixtures("db")
async def test_assistant_enabled_reports_unreachable_ollama_as_503(enabled_app: FastAPI, db: Any) -> None:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=enabled_app), base_url="http://t") as c:
        assert (await c.get("/api/v1/features")).json() == {"assistant": True}
        user = await _token(db, __import__("backend_engine.shared.auth.principal", fromlist=["Role"]).Role.USER)
        r = await c.post("/api/v1/assistant/respond", headers=auth(user), json={"text": "привет"})
        assert r.status_code == 503 and "Ollama" in r.json()["detail"]
        assert (await c.post("/api/v1/assistant/respond", json={"text": "x"})).status_code == 401
        assert (await c.post("/api/v1/assistant/respond", headers=auth(user), json={"text": ""})).status_code == 422


@pytest.mark.usefixtures("db")
async def test_assistant_disabled_means_no_routes(settings: Settings) -> None:
    app = create_app(replace(settings, maintenance_interval=3600.0))
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            assert (await c.post("/api/v1/assistant/respond", json={"text": "x"})).status_code == 404
