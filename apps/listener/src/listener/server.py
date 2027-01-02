"""From the sound of an answer to which answer it is. It keeps nothing, calls nobody. See ADR 0072."""

import json
import logging
import sys
import time
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import BoundedSemaphore
from typing import Any, NamedTuple, Protocol
from urllib.parse import parse_qsl, urlsplit

from listener.ear import BYTES_A_SECOND, Ear
from listener.words import FEWEST_PARTS, MOST_PARTS, TONGUES, Heard

# The page stops after six seconds. A little more, for what a browser adds.
MOST_BYTES = BYTES_A_SECOND * 8
MOST_AT_ONCE = 4
# To receive a request from the next process on the same computer.
PATIENCE_S = 5.0
type Told = tuple[int, dict[str, str]]
log = logging.getLogger(__name__)


class Hears(Protocol):
    def hear(self, sound: bytes, first: int, second: int, /) -> Heard: ...


class Asked(NamedTuple):
    language: str
    first: int
    second: int


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        ears: Mapping[str, Hears],
        *,
        most_at_once: int = MOST_AT_ONCE,
        patience_s: float = PATIENCE_S,
    ) -> None:
        super().__init__(address, Handler)
        self.ears, self.patience_s = ears, patience_s
        self.places = BoundedSemaphore(most_at_once)

    def handle_error(self, request: Any, client_address: Any) -> None:
        # Only the kind of error: its text could hold words of a child.
        log.warning("request broke: %s", type(sys.exception()).__name__)


class Handler(BaseHTTPRequestHandler):
    server: Server

    def do_GET(self) -> None:
        self._send((200, {}) if self.path == "/health" else (404, {"code": "unknown"}))

    def do_POST(self) -> None:
        size = self.headers.get("Content-Length", "")
        if urlsplit(self.path).path != "/answer":
            self._send((404, {"code": "unknown"}))
        elif not size.isdecimal() or int(size) > MOST_BYTES:
            self._send((413, {"code": "too_large"}))
        elif not self.server.places.acquire(blocking=False):
            self._send((503, {"code": "busy"}))
        else:
            try:
                told = self._answer(self._receive(int(size)))
            finally:
                self.server.places.release()
            # After the place is free: who has an answer may ask again at once.
            self._send(told)

    def _answer(self, sound: bytes) -> Told:
        try:
            asked = asked_in(urlsplit(self.path).query, self.server.ears)
        except ValueError:
            asked = None
        if asked is None or not sound or len(sound) % 2:
            log.info("%d bytes: invalid", len(sound))
            return 422, {"code": "invalid"}
        began = time.monotonic()
        heard = self.server.ears[asked.language].hear(sound, asked.first, asked.second)
        # Not which answer: a log would say what a child chose.
        log.info(
            "%s, %.1f s of sound, %.2f s",
            asked.language,
            len(sound) / BYTES_A_SECOND,
            time.monotonic() - began,
        )
        return 200, {"heard": heard}

    def _receive(self, size: int) -> bytes:
        end = time.monotonic() + self.server.patience_s
        self.connection.settimeout(self.server.patience_s)
        content = bytearray()
        while len(content) < size:
            piece = self.rfile.read1(size - len(content))
            if not piece or time.monotonic() > end:
                raise TimeoutError
            content += piece
        return bytes(content)

    def _send(self, told: Told) -> None:
        status, said = told
        content = json.dumps(said).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        """What was asked is in the lines above, without an address."""


def asked_in(query: str, ears: Mapping[str, Hears]) -> Asked:
    """Exactly a language and two different pieces. Raise `ValueError`."""
    said = parse_qsl(query, keep_blank_values=True, strict_parsing=True)
    if sorted(name for name, _ in said) != ["first", "language", "second"]:
        raise ValueError
    given = dict(said)
    asked = Asked(given["language"], _parts(given["first"]), _parts(given["second"]))
    if asked.language not in ears or asked.first == asked.second:
        raise ValueError
    return asked


def _parts(said: str) -> int:
    if not (said.isascii() and said.isdecimal()) or not FEWEST_PARTS <= int(said) <= MOST_PARTS:
        raise ValueError
    return int(said)


def settle() -> dict[str, Ear]:
    """Each ear listens once before: who answers is ready."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ears = {language: Ear(language) for language in TONGUES}
    for ear in ears.values():
        ear.hear(bytes(BYTES_A_SECOND), 2, 3)
    return ears


if __name__ == "__main__":
    Server(("0.0.0.0", 8000), settle()).serve_forever()
