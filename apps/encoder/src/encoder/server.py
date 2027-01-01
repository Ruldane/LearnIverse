"""Gives the meaning of a question or of a page as numbers. It keeps nothing, calls nobody. See ADR 0034."""

import json
import logging
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import BoundedSemaphore, Condition
from typing import Any, Protocol

from encoder.model import Model
from encoder.passages import cut

MOST_BYTES = 500_000
MOST_LINES = 5_000
# Less than ten seconds of work. A page of a book has less than 30.
MOST_PASSAGES = 200
MOST_AT_ONCE = 8
# To receive a request from the next process on the same computer.
PATIENCE_S = 10.0
PIECE = 1 << 16
log = logging.getLogger(__name__)


class TooLong(Exception):
    """This page would keep the others waiting."""


class Meaning(Protocol):
    space: str

    def size(self, text: str) -> int: ...
    def question(self, text: str) -> list[float]: ...
    def passage(self, text: str) -> list[float]: ...


class Turn:
    """One text at a time. A person waits for a question, nobody waits for a page: questions go first."""

    def __init__(self) -> None:
        self._changed = Condition()
        self._taken = False
        self._questions = 0

    @contextmanager
    def take(self, *, question: bool) -> Iterator[None]:
        with self._changed:
            self._questions += question
            self._changed.wait_for(lambda: not self._taken and (question or not self._questions))
            self._questions -= question
            self._taken = True
        try:
            yield
        finally:
            with self._changed:
                self._taken = False
                self._changed.notify_all()


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        model: Meaning,
        *,
        most_at_once: int = MOST_AT_ONCE,
        patience_s: float = PATIENCE_S,
    ) -> None:
        super().__init__(address, Handler)
        self.model, self.patience_s = model, patience_s
        self.places, self.turn = BoundedSemaphore(most_at_once), Turn()

    def handle_error(self, request: Any, client_address: Any) -> None:
        # Only the kind of error: its text could hold words of a page.
        log.warning("request broke: %s", type(sys.exception()).__name__)


class Handler(BaseHTTPRequestHandler):
    server: Server

    def do_GET(self) -> None:
        self._say(*((200, {}) if self.path == "/health" else (404, {"code": "unknown"})))

    def do_POST(self) -> None:
        size = self.headers.get("Content-Length", "")
        if self.path not in ("/question", "/page"):
            self._say(404, {"code": "unknown"})
        elif not size.isdecimal() or int(size) > MOST_BYTES:
            self._say(413, {"code": "too_large"})
        elif not self.server.places.acquire(blocking=False):
            self._say(503, {"code": "busy"})
        else:
            try:
                answer = self._answer(int(size))
            finally:
                self.server.places.release()
            # After the place is free: who has an answer may ask again at once.
            self._say(*answer)

    def _answer(self, size: int) -> tuple[int, dict[str, Any]]:
        content = self._receive(size)
        began = time.monotonic()
        try:
            asked = _words(content) if self.path == "/question" else _lines(content)
        except (ValueError, RecursionError):
            log.info("%s, %d bytes: invalid", self.path, size)
            return 422, {"code": "invalid"}
        try:
            said = self._question(asked) if isinstance(asked, str) else self._page(asked)
        except TooLong:
            log.info("%s, %d bytes: too long", self.path, size)
            return 422, {"code": "too_long"}
        seconds, passages = time.monotonic() - began, len(said.get("passages", ()))
        log.info("%s, %d bytes, %.2f s, %d passages", self.path, size, seconds, passages)
        return 200, {"space": self.server.model.space, **said}

    def _receive(self, size: int) -> bytes:
        end = time.monotonic() + self.server.patience_s
        self.connection.settimeout(self.server.patience_s)
        content = bytearray()
        while len(content) < size:
            piece = self.rfile.read1(min(size - len(content), PIECE))
            if not piece or time.monotonic() > end:
                raise TimeoutError
            content += piece
        return bytes(content)

    def _question(self, words: str) -> dict[str, Any]:
        with self.server.turn.take(question=True):
            return {"vector": self.server.model.question(words)}

    def _page(self, lines: list[str]) -> dict[str, Any]:
        found = cut(lines, self.server.model.size)
        if len(found) > MOST_PASSAGES:
            raise TooLong
        passages = []
        for passage in found:
            with self.server.turn.take(question=False):
                vector = self.server.model.passage(passage.text)
            passages.append({"first": passage.first, "last": passage.last, "vector": vector})
        return {"passages": passages}

    def _say(self, status: int, said: dict[str, Any]) -> None:
        content = json.dumps(said).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        """What was asked is in the lines above, without an address."""


def _words(content: bytes) -> str:
    match json.loads(content):
        case {"words": str(words), **more} if not more and words.strip():
            return _text(words)
    raise ValueError("not a question")


def _lines(content: bytes) -> list[str]:
    match json.loads(content):
        case {"lines": list(lines), **more} if not more and len(lines) <= MOST_LINES:
            return [_text(line) for line in lines]
    raise ValueError("not a page")


def _text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("not a text")
    # JSON can hold half of a letter. This refuses it.
    value.encode()
    return value


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # The model is read first: who answers is ready.
    Server(("0.0.0.0", 8000), Model()).serve_forever()
