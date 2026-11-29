import json
import uuid

import httpx

from assistant_voice.__main__ import VoiceConfig, ask, handle_one_utterance

CFG = VoiceConfig(api_url="http://t", api_token="x", model_path="m")


class FakeListener:
    def __init__(self, woke: bool = True, phrase: str = "включи свет") -> None:
        self.woke, self.phrase, self.flushed = woke, phrase, False

    async def wait_for_wake_word(self, word: str, *, timeout: float | None = None) -> bool:
        return self.woke

    async def recognize_phrase(self, *, timeout: float = 10.0) -> str:
        return self.phrase

    def flush(self) -> None:
        self.flushed = True


def client(status: int = 200, body: dict[str, object] | None = None) -> tuple[httpx.AsyncClient, list[dict[str, object]]]:
    sent: list[dict[str, object]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        sent.append(json.loads(req.content))
        return httpx.Response(status, json=body or {"text": "Свет включён"})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://t"), sent


async def test_phrase_goes_to_backend_and_answer_is_spoken() -> None:
    http, sent = client()
    spoken: list[str] = []

    async def speak(t: str) -> None:
        spoken.append(t)

    sid, lst = uuid.uuid4(), FakeListener()
    assert await handle_one_utterance(lst, http, speak, CFG, sid) is True
    assert sent == [{"text": "включи свет", "session_id": str(sid)}]
    assert spoken == ["Свет включён"] and lst.flushed


async def test_nothing_said_means_no_request() -> None:
    http, sent = client()

    async def speak(t: str) -> None:
        raise AssertionError("must not speak")

    assert await handle_one_utterance(FakeListener(phrase="  "), http, speak, CFG, uuid.uuid4()) is False
    assert await handle_one_utterance(FakeListener(woke=False), http, speak, CFG, uuid.uuid4()) is False
    assert sent == []


async def test_errors_become_spoken_messages() -> None:
    for status, expected in ((401, "Нет доступа"), (404, "выключен"), (503, "недоступен")):
        http, _ = client(status, {"detail": "x"})
        assert expected in await ask(http, "привет", uuid.uuid4(), "ru")

    def boom(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    down = httpx.AsyncClient(transport=httpx.MockTransport(boom), base_url="http://t")
    assert "недоступен" in await ask(down, "привет", uuid.uuid4(), "ru")
    assert "unavailable" in await ask(down, "hi", uuid.uuid4(), "en")
