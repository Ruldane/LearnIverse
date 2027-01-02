"""The real server with the real voices, and a client that speaks to it."""

import http.client
import json
import sys
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

import pytest

from speaker.server import Server, Speaks
from speaker.voice import Voice, speaking

FAKE = [sys.executable, str(Path(__file__).parent / "fake_program.py")]


class Client:
    def __init__(self, port: int) -> None:
        self.port = port

    def connection(self) -> http.client.HTTPConnection:
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)

    def ask(self, path: str, body: object = None, method: str = "POST") -> tuple[int, str, bytes]:
        content = body if isinstance(body, bytes) else json.dumps(body).encode()
        connection = self.connection()
        try:
            connection.request(method, path, content)
            answer = connection.getresponse()
            return answer.status, answer.headers["Content-Type"], answer.read()
        finally:
            connection.close()

    def code(self, path: str, body: object = None, method: str = "POST") -> tuple[int, object]:
        status, kind, said = self.ask(path, body, method)
        assert kind == "application/json"
        return status, json.loads(said).get("code")


@contextmanager
def serving(
    voices: Mapping[str, Speaks], *, most_at_once: int = 6, patience_s: float = 10
) -> Iterator[Client]:
    server = Server(("127.0.0.1", 0), voices, most_at_once=most_at_once, patience_s=patience_s)
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()
    try:
        yield Client(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.fixture
def fake() -> Iterator[Voice]:
    with Voice("en", FAKE, patience_s=1) as voice:
        yield voice


@pytest.fixture(scope="session")
def voices() -> Iterator[dict[str, Voice]]:
    with speaking("en", "fr") as both:
        yield both


@pytest.fixture(scope="session")
def client(voices: dict[str, Voice]) -> Iterator[Client]:
    with serving(voices) as client:
        yield client
