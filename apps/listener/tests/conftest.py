"""The real server with the real models, and a client that speaks to it."""

import http.client
import json
import wave
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

import pytest
from listener.ear import Ear
from listener.server import Hears, Server

SOUNDS = Path(__file__).parent / "sounds"


def sound(name: str) -> bytes:
    """Said by the voices of `apps/speaker`. No child was recorded."""
    with wave.open(str(SOUNDS / f"{name}.wav")) as file:
        assert (file.getnchannels(), file.getsampwidth(), file.getframerate()) == (1, 2, 16_000)
        return bytes(file.readframes(file.getnframes()))


class Client:
    def __init__(self, port: int) -> None:
        self.port = port

    def connection(self) -> http.client.HTTPConnection:
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)

    def ask(self, path: str, body: bytes = b"", method: str = "POST") -> tuple[int, dict[str, str]]:
        connection = self.connection()
        try:
            connection.request(method, path, body)
            answer = connection.getresponse()
            assert answer.headers["Content-Type"] == "application/json"
            told: dict[str, str] = json.loads(answer.read())
            return answer.status, told
        finally:
            connection.close()


@contextmanager
def serving(ears: Mapping[str, Hears], *, most_at_once: int = 4, patience_s: float = 10) -> Iterator[Client]:
    server = Server(("127.0.0.1", 0), ears, most_at_once=most_at_once, patience_s=patience_s)
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()
    try:
        yield Client(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.fixture(scope="session")
def ears() -> dict[str, Ear]:
    return {"en": Ear("en"), "fr": Ear("fr")}


@pytest.fixture(scope="session")
def client(ears: dict[str, Ear]) -> Iterator[Client]:
    with serving(ears) as client:
        yield client
