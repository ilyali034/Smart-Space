"""Run:  VOICE_API_TOKEN=ss_... VOSK_MODEL=/path/to/vosk-model python -m assistant_voice

Flow: wait for the wake word -> listen to one phrase -> POST /api/v1/assistant/respond -> speak the answer.
Risky commands are never confirmed by voice: the answer tells the user to confirm in the app."""

import asyncio
import logging
import os
import signal
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

log = logging.getLogger("assistant_voice")


@dataclass(frozen=True, slots=True)
class VoiceConfig:
    api_url: str
    api_token: str
    model_path: str
    wake_word: str = "алекса"
    language: str = "ru"
    phrase_timeout: float = 10.0

    @classmethod
    def from_env(cls) -> "VoiceConfig":
        token, model = os.getenv("VOICE_API_TOKEN", ""), os.getenv("VOSK_MODEL", "")
        if not token or not model:
            raise RuntimeError("VOICE_API_TOKEN and VOSK_MODEL must be set")
        return cls(
            api_url=os.getenv("VOICE_API_URL", "http://localhost:8000").rstrip("/"),
            api_token=token,
            model_path=model,
            wake_word=os.getenv("VOICE_WAKE_WORD", "алекса").lower(),
            language=os.getenv("ASSISTANT_LANG", "ru"),
        )


class Listener(Protocol):
    async def wait_for_wake_word(self, word: str, *, timeout: float | None = None) -> bool: ...
    async def recognize_phrase(self, *, timeout: float = 10.0) -> str: ...
    def flush(self) -> None: ...


Speaker = Callable[[str], Awaitable[None]]

_ERRORS = {
    "ru": {"unavailable": "Ассистент недоступен.", "auth": "Нет доступа, проверьте токен.", "off": "Ассистент выключен на сервере."},
    "en": {"unavailable": "The assistant is unavailable.", "auth": "Access denied, check the token.", "off": "The assistant is disabled on the server."},
}


async def ask(http: httpx.AsyncClient, text: str, session_id: uuid.UUID, lang: str) -> str:
    msgs = _ERRORS.get(lang, _ERRORS["en"])
    try:
        r = await http.post("/api/v1/assistant/respond", json={"text": text, "session_id": str(session_id)})
    except httpx.HTTPError:
        return msgs["unavailable"]
    if r.status_code in (401, 403):
        return msgs["auth"]
    if r.status_code == 404:
        return msgs["off"]
    if r.status_code != 200:
        return msgs["unavailable"]
    body: dict[str, Any] = r.json()
    return str(body.get("text") or "")


async def handle_one_utterance(
    listener: Listener, http: httpx.AsyncClient, speak: Speaker, cfg: VoiceConfig, session_id: uuid.UUID
) -> bool:
    """One wake-word cycle. Returns False when nothing was said."""
    if not await listener.wait_for_wake_word(cfg.wake_word, timeout=None):
        return False
    phrase = (await listener.recognize_phrase(timeout=cfg.phrase_timeout)).strip()
    if not phrase:
        return False
    log.info("heard: %s", phrase)
    answer = await ask(http, phrase, session_id, cfg.language)
    if answer:
        await speak(answer)
        listener.flush()  # do not hear our own voice
    return True


async def _pyttsx3_speaker() -> Speaker:
    import pyttsx3

    engine = pyttsx3.init()

    async def speak(text: str) -> None:
        def run() -> None:
            engine.say(text)
            engine.runAndWait()

        await asyncio.get_running_loop().run_in_executor(None, run)

    return speak


async def run(cfg: VoiceConfig) -> None:
    from backend_engine_python.modules.assistant.voice import VoiceRecognizer  # needs vosk + sounddevice

    listener = VoiceRecognizer(cfg.model_path)
    speak = await _pyttsx3_speaker()
    session_id = uuid.uuid4()
    async with httpx.AsyncClient(
        base_url=cfg.api_url, headers={"Authorization": f"Bearer {cfg.api_token}"}, timeout=httpx.Timeout(130.0, connect=5.0)
    ) as http:
        log.info("listening for '%s'", cfg.wake_word)
        while True:
            try:
                await handle_one_utterance(listener, http, speak, cfg, session_id)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("voice cycle failed")
                await asyncio.sleep(1.0)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    async def _main() -> None:
        task = asyncio.create_task(run(VoiceConfig.from_env()))
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                asyncio.get_running_loop().add_signal_handler(sig, task.cancel)
            except NotImplementedError:  # Windows
                pass
        try:
            await task
        except asyncio.CancelledError:
            log.info("stopped")

    asyncio.run(_main())


if __name__ == "__main__":
    main()
