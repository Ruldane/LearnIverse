"""From a sound to which answer or which line it is. It keeps nothing, calls nobody. See ADR 0072 and 0073."""

import json
import logging
import sys
import time
from collections.abc import Mapping, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import BoundedSemaphore
from typing import Any, NamedTuple, Protocol
from urllib.parse import parse_qsl, urlsplit

from listener.ear import BYTES_A_SECOND, Ear
from listener.lines import MOST_LETTERS, PLACES, Line
from listener.words import FEWEST_PARTS, MOST_PARTS, TONGUES, Heard

# The page stops after six seconds for an answer, after ten for a line. A browser adds a little.
MOST_BYTES = {"/answer": BYTES_A_SECOND * 8, "/line": BYTES_A_SECOND * 12}
MOST_AT_ONCE = 4
# To receive a request from the next process on the same computer.
PATIENCE_S = 5.0
type Told = tuple[int, dict[str, str]]
log = logging.getLogger(__name__)


class Hears(Protocol):
    def hear(self, sound: bytes, first: int, second: int, /) -> Heard: ...

    def hear_line(self, sound: bytes, lines: Sequence[str], /) -> Line: ...

    def knows(self, line: str, /) -> bool: ...


class Pieces(NamedTuple):
    language: str
    first: int
    second: int

    def hear(self, ear: Hears, sound: bytes) -> Heard:
        return ear.hear(sound, self.first, self.second)


class Lines(NamedTuple):
    language: str
    lines: Sequence[str]

    def hear(self, ear: Hears, sound: bytes) -> Line:
        return ear.hear_line(sound, self.lines)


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
        most = MOST_BYTES.get(urlsplit(self.path).path)
        if most is None:
            self._send((404, {"code": "unknown"}))
        elif not size.isdecimal() or int(size) > most:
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
            asked = asked_in(self.path, self.server.ears)
        except ValueError:
            asked = None
        if asked is None or not sound or len(sound) % 2:
            log.info("%d bytes: invalid", len(sound))
            return 422, {"code": "invalid"}
        began = time.monotonic()
        heard = asked.hear(self.server.ears[asked.language], sound)
        # Not which answer, nor which line: a log would say what a child chose.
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


def asked_in(address: str, ears: Mapping[str, Hears]) -> Pieces | Lines:
    """Exactly what the address needs, and nothing more. Raise `ValueError`."""
    asked = urlsplit(address)
    said = parse_qsl(asked.query, keep_blank_values=True, strict_parsing=True)
    return (_lines if asked.path == "/line" else _pieces)(said, ears)


def _pieces(said: Sequence[tuple[str, str]], ears: Mapping[str, Hears]) -> Pieces:
    """A language and two different pieces."""
    if sorted(name for name, _ in said) != ["first", "language", "second"]:
        raise ValueError
    given = dict(said)
    asked = Pieces(given["language"], _parts(given["first"]), _parts(given["second"]))
    if asked.language not in ears or asked.first == asked.second:
        raise ValueError
    return asked


def _lines(said: Sequence[tuple[str, str]], ears: Mapping[str, Hears]) -> Lines:
    """A language, and three lines that can be heard."""
    if sorted(name for name, _ in said) != ["language", *["line"] * len(PLACES)]:
        raise ValueError
    asked = Lines(dict(said)["language"], [value for name, value in said if name == "line"])
    ear = ears.get(asked.language)
    if ear is None or not all(len(line) <= MOST_LETTERS and ear.knows(line) for line in asked.lines):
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
