"""Assistant -> (fake Ollama over real HTTP streaming) -> OllamaClient -> real CommandService -> PostgreSQL."""

import asyncio
import json
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend_engine_python.modules.assistant.config import EngineConfig
from backend_engine_python.modules.assistant.dto import AssistantRequestDto
from backend_engine_python.modules.assistant.ollama import OllamaClient
from backend_engine_python.modules.assistant.service import AssistantService
from backend_engine_python.modules.assistant.types import OllamaError, OllamaErrorKind
from backend_engine_python.modules.commands.service import CommandService
from backend_engine_python.modules.commands.uow import CommandsUnitOfWork
from backend_engine_python.modules.devices.dto import Availability, CreateDeviceDto, DeviceType
from backend_engine_python.modules.devices.service import DeviceService
from backend_engine_python.modules.devices.uow import DevicesUnitOfWork
from backend_engine_python.shared.auth.principal import Principal, Role
from backend_engine_python.shared.events.bus import EventBus


def ndjson(*chunks: dict[str, Any]) -> bytes:
    return ("\n".join(json.dumps(c) for c in chunks) + "\n").encode()


def fake_ollama(script: list[bytes], seen: list[dict[str, Any]]) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:7b"}]})
        seen.append(json.loads(request.content))
        return httpx.Response(200, content=script.pop(0))

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://ollama")


TOOL_TURN = ndjson(
    {"message": {"content": "", "tool_calls": [{"function": {"name": "execute_command",
                                                              "arguments": {"slug": "lamp", "action": "turn_on"}}}]}},
    {"done": True},
)
ANSWER_TURN = ndjson({"message": {"content": "Свет "}}, {"message": {"content": "включён"}}, {"done": True})


@pytest.mark.usefixtures("db")
async def test_full_assistant_round_trip(db: async_sessionmaker[AsyncSession]) -> None:
    bus = EventBus()
    gateway = Principal(id="gw", role=Role.GATEWAY)
    admin = Principal(id="u-admin", role=Role.ADMIN)
    devices = DeviceService(lambda: DevicesUnitOfWork(db, bus))

    class AckingDispatcher:
        """Stands in for broker + device + gateway: acknowledges shortly after dispatch."""

        async def dispatch(self, command: Any) -> None:
            async def ack() -> None:
                await asyncio.sleep(0.2)
                await commands.on_ack(gateway, command.command_id, True)

            self.task = asyncio.create_task(ack())

    commands = CommandService(lambda: CommandsUnitOfWork(db, bus), AckingDispatcher())  # type: ignore[arg-type]
    await devices.create(admin, CreateDeviceDto(slug="lamp", name="Lamp", type=DeviceType.SMART_LIGHT,
                                                capabilities=["on_off"]))
    await devices.set_availability(gateway, "lamp", Availability.ONLINE)

    seen: list[dict[str, Any]] = []
    http = fake_ollama([TOOL_TURN, ANSWER_TURN], seen)
    service = AssistantService(devices, commands, EngineConfig(ack_wait=3.0), http)
    await service.check()

    out = await service.respond(admin, AssistantRequestDto(text="включи свет"))

    assert out.text == "Свет включён"  # streamed chunks were joined
    assert [(c.slug, c.action, c.status, c.ok) for c in out.commands] == [("lamp", "turn_on", "acknowledged", True)]
    stored = await commands.list_commands(admin)
    assert len(stored) == 1 and stored[0].source.value == "ai"
    assert seen[0]["model"] == "qwen2.5:7b" and seen[0]["tools"][0]["function"]["name"] == "execute_command"
    # the tool result was fed back to the model on the second turn
    assert any(m["role"] == "tool" and "acknowledged" in m["content"] for m in seen[1]["messages"])


async def test_ollama_errors_are_classified() -> None:
    def respond(status: int, body: str) -> OllamaClient:
        t = httpx.MockTransport(lambda r: httpx.Response(status, text=body))
        return OllamaClient(httpx.AsyncClient(transport=t, base_url="http://o"), model="m")

    with pytest.raises(OllamaError) as e1:
        await respond(400, json.dumps({"error": "registry.ollama.ai/library/m does not support tools"})).chat([])
    assert e1.value.kind is OllamaErrorKind.NO_TOOLS_SUPPORT
    with pytest.raises(OllamaError) as e2:
        await respond(404, json.dumps({"error": "model 'm' not found"})).chat([])
    assert e2.value.kind is OllamaErrorKind.MODEL_NOT_FOUND

    def boom(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    down = OllamaClient(httpx.AsyncClient(transport=httpx.MockTransport(boom), base_url="http://o"), model="m")
    with pytest.raises(OllamaError) as e3:
        await down.chat([])
    assert e3.value.kind is OllamaErrorKind.UNREACHABLE

    with pytest.raises(OllamaError) as e4:
        await respond(200, json.dumps({"models": []})).check()
    assert e4.value.kind is OllamaErrorKind.MODEL_NOT_FOUND
