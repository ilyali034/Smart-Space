import asyncio
import json
import logging
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Any, Protocol
from uuid import UUID, uuid4

import httpx

from backend_engine_python.modules.assistant.config import EngineConfig
from backend_engine_python.modules.assistant.types import ChatMessage
from backend_engine_python.modules.assistant.dto import AssistantRequestDto, AssistantResponseDto, CommandExecutionDto
from backend_engine_python.modules.assistant.ollama import OllamaClient
from backend_engine_python.modules.commands.dto import SubmitCommandDto
from backend_engine_python.modules.commands.service import CommandService
from backend_engine_python.modules.devices.exceptions import DeviceDisabled, DeviceNotFound
from backend_engine_python.modules.devices.service import DeviceService
from backend_engine_python.modules.safety.types import CommandSource
from backend_engine_python.shared.auth.principal import Permission, Principal, require

log = logging.getLogger(__name__)
_MAX_DEVICES_IN_PROMPT = 60


class ChatBackend(Protocol):
    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        *,
        on_token: Callable[[str], None] | None = None,
    ) -> ChatMessage: ...


_FINAL_STATUSES = frozenset({"acknowledged", "failed", "timed_out", "rejected", "cancelled", "expired"})
_ACCEPTED_STATUSES = frozenset({"approved", "dispatched", "acknowledged", "awaiting_confirmation"})
_POLL_INTERVAL = 0.25


class SmartSpaceClient:
    """What the model may do, always as the calling user and through the Safety Engine."""

    def __init__(self, device_service: DeviceService, command_service: CommandService, actor: Principal) -> None:
        self._devices = device_service
        self._commands = command_service
        self._actor = actor

    async def list_devices(self, limit: int = _MAX_DEVICES_IN_PROMPT) -> list[dict[str, Any]]:
        devices = await self._devices.list_devices(self._actor, limit=limit)
        return [d.model_dump(mode="json") for d in devices]

    async def execute_command(
        self, slug: str, action: str, parameters: dict[str, Any], *, ack_wait: float
    ) -> dict[str, Any]:
        dto = SubmitCommandDto(
            command_id=uuid4(),  # never trust a model-provided id
            action=action,
            parameters=parameters,
            source=CommandSource.AI,  # AI commands can never self-confirm risky actions
        )
        cmd = await self._commands.submit(self._actor, slug, dto)
        deadline = time.monotonic() + ack_wait
        while cmd.status.value in ("approved", "dispatched") and time.monotonic() < deadline:
            await asyncio.sleep(_POLL_INTERVAL)
            cmd = await self._commands.get(self._actor, cmd.command_id)
        status = cmd.status.value
        return {
            "ok": status in _ACCEPTED_STATUSES,
            "executed": status == "acknowledged",
            "status": status,
            "reasons": list(cmd.decision_reasons),
            "command_id": str(cmd.command_id),
            "slug": slug,
            "action": action,
            "parameters": parameters,
        }


class ToolExecutor:
    def __init__(self, api: SmartSpaceClient, *, ack_wait: float, max_commands: int) -> None:
        self._api = api
        self._ack_wait = ack_wait
        self._max_commands = max_commands
        self._commands: list[dict[str, Any]] = []
        self._turn_commands = 0

    def new_turn(self) -> None:
        self._turn_commands = 0
        self._commands = []

    @property
    def commands(self) -> list[dict[str, Any]]:
        return self._commands

    async def execute(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "execute_command":
            return await self._execute_command(arguments)
        return {"ok": False, "error": {"code": "unknown_tool", "message": f"Unknown tool: {name}"}}

    async def _execute_command(self, args: dict[str, Any]) -> dict[str, Any]:
        slug, action, parameters = args.get("slug"), args.get("action"), args.get("parameters") or {}
        if not isinstance(slug, str) or not isinstance(action, str) or not isinstance(parameters, dict):
            return {"ok": False, "error": {"code": "invalid_arguments", "message": "slug and action must be strings, parameters an object"}}
        if self._turn_commands >= self._max_commands:
            return {"ok": False, "error": {"code": "too_many_commands", "message": "Command limit reached for this turn"}}
        self._turn_commands += 1
        try:
            result = await self._api.execute_command(slug, action, parameters, ack_wait=self._ack_wait)
        except (DeviceNotFound, DeviceDisabled, ValueError) as exc:
            result = {"ok": False, "status": "error", "slug": slug, "action": action, "parameters": parameters, "error": str(exc)}
        self._commands.append(result)
        return result


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "execute_command",
            "description": "Send a command to a device. Returns the command status. Risky commands return awaiting_confirmation: a human must confirm them, you cannot.",
            "parameters": {
                "type": "object",
                "properties": {
                    "slug": {"type": "string", "description": "Device slug (e.g. living_lamp)"},
                    "action": {"type": "string", "description": "turn_on, turn_off or set_brightness"},
                    "parameters": {"type": "object", "description": "e.g. {\"brightness\": 50}"},
                },
                "required": ["slug", "action"],
            },
        },
    },
]


def _device_view(device: dict[str, Any]) -> dict[str, Any]:
    return {
        "slug": device.get("slug"),
        "name": device.get("name"),
        "type": device.get("type"),
        "availability": device.get("availability"),
        "actions": device.get("capabilities", []),
        "state": device.get("state", {}),
    }


def build_system_prompt(language: str, devices_block: str) -> str:
    if language == "ru":
        return (
            "Ты — голосовой ассистент умного дома Smart Space. "
            "Твоя задача — управлять устройствами через инструменты. "
            "Всегда вызывай инструменты для действий; не придумывай результаты. "
            "Если команда вернула awaiting_confirmation, скажи, что её должен подтвердить человек в приложении; сам подтвердить ты не можешь. "
            "Отвечай кратко на русском.\n\n"
            f"Доступные устройства:\n{devices_block or '(нет)'}"
        )
    return (
        "You are the Smart Space voice assistant. "
        "Control devices via tools; never fabricate results. "
        "If a command returns awaiting_confirmation, tell the user a human must confirm it in the app; you cannot. "
        "Reply concisely in English.\n\n"
        f"Available devices:\n{devices_block or '(none)'}"
    )


def fallback_text(language: str, commands: list[dict[str, Any]]) -> str:
    if not commands:
        return "Ничего не выполнено." if language == "ru" else "Nothing executed."
    done = sum(1 for c in commands if c.get("ok") or c.get("status") in ("dispatched", "acknowledged", "approved", "awaiting_confirmation"))
    if language == "ru":
        return f"Выполнено команд: {done}."
    return f"Executed {done} command(s)."


class OllamaEngine:
    def __init__(
        self,
        llm: ChatBackend,
        api: SmartSpaceClient,
        *,
        language: str = "ru",
        ack_wait: float = 5.0,
        max_steps: int = 5,
        max_commands_per_turn: int = 3,
        history_turns: int = 6,
        executor: ToolExecutor | None = None,
    ) -> None:
        self._llm = llm
        self._api = api
        self._lang = language
        self._max_steps = max_steps
        self._history_limit = history_turns * 2
        self._history: list[dict[str, str]] = []
        self._tools = executor or ToolExecutor(api, ack_wait=ack_wait, max_commands=max_commands_per_turn)
        self._lock = asyncio.Lock()

    def reset(self) -> None:
        self._history.clear()

    async def respond(self, user_text: str, *, on_token: Callable[[str], None] | None = None) -> AssistantResponseDto:
        async with self._lock:
            return await self._respond(user_text.strip(), on_token)

    async def _respond(self, user_text: str, on_token: Callable[[str], None] | None) -> AssistantResponseDto:
        if not user_text:
            return AssistantResponseDto(text="")

        self._tools.new_turn()
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": build_system_prompt(self._lang, await self._devices_block())},
            *self._history,
            {"role": "user", "content": user_text},
        ]
        final = ""
        steps = 0
        for steps in range(1, self._max_steps + 1):
            msg = await self._llm.chat(messages, TOOLS, on_token=on_token)
            messages.append(msg.as_history())
            if not msg.tool_calls:
                final = msg.content
                break
            for call in msg.tool_calls:
                if call.parse_error:
                    result: dict[str, Any] = {"ok": False, "error": {"code": "invalid_arguments", "message": call.parse_error}}
                else:
                    result = await self._tools.execute(call.name, call.arguments)
                log.info("tool %s(%s) -> %s", call.name, call.arguments, {k: result.get(k) for k in ("ok", "status", "executed")})
                messages.append({"role": "tool", "tool_name": call.name, "content": json.dumps(result, ensure_ascii=False)})
        else:
            log.warning("no final answer after %d steps", self._max_steps)

        commands = list(self._tools.commands)
        text = final or fallback_text(self._lang, commands)
        self._remember(user_text, text)

        cmd_dtos = [
            CommandExecutionDto(
                command_id=c.get("command_id", ""),
                slug=c.get("slug", ""),
                action=c.get("action", ""),
                parameters=c.get("parameters", {}),
                ok=c.get("ok", False),
                status=c.get("status", "unknown"),
                reasons=c.get("reasons", []),
                error=(c.get("error") if isinstance(c.get("error"), str) else None),
            )
            for c in commands
        ]
        pending = [c["command_id"] for c in commands if c.get("status") == "awaiting_confirmation"]
        return AssistantResponseDto(text=text, commands=cmd_dtos, steps=steps, pending_confirmation=pending)

    async def _devices_block(self) -> str:
        try:
            devices = await self._api.list_devices(limit=_MAX_DEVICES_IN_PROMPT)
        except Exception as exc:
            log.warning("device list unavailable: %s", exc)
            return "(device list unavailable right now)"
        lines = []
        for d in devices:
            v = _device_view(d)
            lines.append(
                f"- {v['slug']} | {v['name']} | {v['type']} | {v['availability']} | "
                f"{','.join(v['actions']) or 'read-only'} | {v['state']}"
            )
        return "\n".join(lines)

    def _remember(self, user: str, assistant: str) -> None:
        self._history += [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}]
        del self._history[: -self._history_limit]


class AssistantService:
    """Optional feature: only created when ASSISTANT_ENABLED=true."""

    def __init__(
        self,
        device_service: DeviceService,
        command_service: CommandService,
        config: EngineConfig,
        http: httpx.AsyncClient,
    ) -> None:
        self._devices = device_service
        self._commands = command_service
        self._config = config
        self._llm = OllamaClient(
            http,
            model=config.model,
            keep_alive=config.keep_alive,
            temperature=config.temperature,
            num_ctx=config.num_ctx,
        )
        self._sessions: OrderedDict[tuple[str, UUID | None], OllamaEngine] = OrderedDict()

    async def check(self) -> None:
        """Raises OllamaError when Ollama is down or the model is not pulled."""
        await self._llm.check()

    def _engine(self, actor: Principal, session_id: UUID | None) -> OllamaEngine:
        key = (actor.id, session_id)  # sessions are per user: one user never sees another's history
        engine = self._sessions.get(key)
        if engine is None:
            c = self._config
            engine = OllamaEngine(
                self._llm,
                SmartSpaceClient(self._devices, self._commands, actor),
                language=c.language,
                ack_wait=c.ack_wait,
                max_steps=c.max_steps,
                max_commands_per_turn=c.max_commands_per_turn,
                history_turns=c.history_turns,
            )
            self._sessions[key] = engine
        self._sessions.move_to_end(key)
        while len(self._sessions) > self._config.max_sessions:
            self._sessions.popitem(last=False)
        return engine

    async def respond(self, actor: Principal, dto: AssistantRequestDto) -> AssistantResponseDto:
        require(actor, Permission.COMMAND_CREATE)
        result = await self._engine(actor, dto.session_id).respond(dto.text)
        result.session_id = dto.session_id
        return result

    def reset_session(self, actor: Principal, session_id: UUID | None) -> None:
        self._sessions.pop((actor.id, session_id), None)
