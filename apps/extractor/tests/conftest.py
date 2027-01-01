"""The real server on a free port of this container, and a client that speaks to it."""

import http.client
import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from threading import Thread
from typing import Any

import pytest

from extractor.server import Server

type Serve = Callable[..., Client]


class Client:
    def __init__(self, port: int) -> None:
        self.port = port

    def connection(self) -> http.client.HTTPConnection:
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=120)

    def ask(self, content: bytes, kind: str = "image/png", method: str = "POST", path: str = "/read") -> Any:
        """The status and what was said. The pictures come after the first line."""
        status, body = self.raw(content, kind, method, path)
        return status, json.loads(body.partition(b"\n")[0]) if body else None

    def raw(
        self, content: bytes, kind: str = "image/png", method: str = "POST", path: str = "/read"
    ) -> tuple[int, bytes]:
        connection = self.connection()
        try:
            connection.request(method, path, content, {"Content-Type": kind})
            answer = connection.getresponse()
            return answer.status, answer.read()
        finally:
            connection.close()

    def pages(self, content: bytes, kind: str = "image/png") -> list[list[dict[str, Any]]]:
        status, said = self.ask(content, kind)
        assert status == 200, said
        pages: list[list[dict[str, Any]]] = said["pages"]
        return pages

    def pictures(self, content: bytes, kind: str = "application/pdf") -> list[bytes | None]:
        """One for each page, None when it has no picture."""
        status, body = self.raw(content, kind)
        assert status == 200, body
        first, _, rest = body.partition(b"\n")
        found: list[bytes | None] = []
        for size in json.loads(first)["pictures"]:
            found.append(rest[:size] if size else None)
            rest = rest[size:]
        assert rest == b"", "something after the pictures"
        return found

    def texts(self, content: bytes, kind: str = "image/png") -> list[list[str]]:
        return [[line["text"] for line in lines] for lines in self.pages(content, kind)]


@contextmanager
def serving(**limits: float) -> Iterator[Client]:
    server = Server(("127.0.0.1", 0), **limits)
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()
    try:
        yield Client(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.fixture(scope="session")
def client() -> Iterator[Client]:
    with serving() as client:
        yield client
