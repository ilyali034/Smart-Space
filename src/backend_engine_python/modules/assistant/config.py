from dataclasses import dataclass

from backend_engine_python.shared.config import Settings


@dataclass(frozen=True, slots=True)
class EngineConfig:
    ollama_url: str = "http://localhost:11434"
    model: str = "qwen2.5:7b"  # any Ollama model with tool support (llama3.1, qwen2.5, mistral-nemo, ...)
    ollama_timeout: float = 120.0  # the first request loads the model into memory: be generous
    keep_alive: str = "30m"
    temperature: float = 0.1  # low: tool calling must be predictable
    num_ctx: int = 4096
    language: str = "ru"  # "ru" or "en"
    ack_wait: float = 5.0  # seconds to wait for the device to acknowledge a command
    max_steps: int = 5  # model <-> tools round trips per user message
    max_commands_per_turn: int = 3  # hard cap, protects against a looping model
    history_turns: int = 6
    max_sessions: int = 200  # per-process cap; least recently used sessions are dropped

    @classmethod
    def from_settings(cls, s: Settings) -> "EngineConfig":
        return cls(
            ollama_url=s.ollama_url,
            model=s.ollama_model,
            ollama_timeout=s.ollama_timeout,
            keep_alive=s.ollama_keep_alive,
            language=s.assistant_language if s.assistant_language in {"ru", "en"} else "en",
        )
