"""The real server with the real model, and a client that speaks to it."""

import http.client
import json
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Thread
from typing import Any

import pytest

from encoder.model import Model
from encoder.server import Meaning, Server


class Client:
    def __init__(self, port: int) -> None:
        self.port = port

    def connection(self) -> http.client.HTTPConnection:
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)

    def ask(self, path: str, body: object = None, method: str = "POST") -> tuple[int, Any]:
        content = body if isinstance(body, bytes) else json.dumps(body).encode()
        connection = self.connection()
        try:
            connection.request(method, path, content)
            answer = connection.getresponse()
            return answer.status, json.loads(answer.read())
        finally:
            connection.close()


@contextmanager
def serving(model: Meaning, *, most_at_once: int = 8, patience_s: float = 10) -> Iterator[Client]:
    server = Server(("127.0.0.1", 0), model, most_at_once=most_at_once, patience_s=patience_s)
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()
    try:
        yield Client(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.fixture(scope="session")
def model() -> Model:
    return Model()


@pytest.fixture(scope="session")
def client(model: Model) -> Iterator[Client]:
    with serving(model) as client:
        yield client
