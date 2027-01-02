"""Says a text aloud. It keeps nothing, calls nobody. See ADR 0070."""

import json
import logging
import sys
import time
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import BoundedSemaphore
from typing import Any, Protocol

from speaker.voice import Silent, speaking
from speaker.words import MOST_LETTERS, words_of

# A letter can be written with twelve signs.
MOST_BYTES = MOST_LETTERS * 12 + 1_000
MOST_AT_ONCE = 6
# To receive a request from the next process on the same computer.
PATIENCE_S = 10.0
type Said = tuple[int, str, bytes]
log = logging.getLogger(__name__)


class Speaks(Protocol):
    def say(self, line: str, /) -> bytes: ...


def _told(status: int, **said: str) -> Said:
    return status, "application/json", json.dumps(said).encode()


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        voices: Mapping[str, Speaks],
        *,
        most_at_once: int = MOST_AT_ONCE,
        patience_s: float = PATIENCE_S,
    ) -> None:
        super().__init__(address, Handler)
        self.voices, self.patience_s = voices, patience_s
        self.places = BoundedSemaphore(most_at_once)

    def handle_error(self, request: Any, client_address: Any) -> None:
        # Only the kind of error: its text could hold words of a lesson.
        log.warning("request broke: %s", type(sys.exception()).__name__)


class Handler(BaseHTTPRequestHandler):
    server: Server

    def do_GET(self) -> None:
        self._send(_told(200) if self.path == "/health" else _told(404, code="unknown"))

    def do_POST(self) -> None:
        size = self.headers.get("Content-Length", "")
        if self.path != "/speech":
            self._send(_told(404, code="unknown"))
        elif not size.isdecimal() or int(size) > MOST_BYTES:
            self._send(_told(413, code="too_large"))
        elif not self.server.places.acquire(blocking=False):
            self._send(_told(503, code="busy"))
        else:
            try:
                said = self._answer(self._receive(int(size)))
            finally:
                self.server.places.release()
            # After the place is free: who has an answer may ask again at once.
            self._send(said)

    def _answer(self, content: bytes) -> Said:
        try:
            line, language = self._asked(content)
        except ValueError:
            log.info("%d bytes: invalid", len(content))
            return _told(422, code="invalid")
        began = time.monotonic()
        try:
            sound = self.server.voices[language].say(line)
        except Silent:
            log.warning("%s, %d letters: silent after %.1f s", language, len(line), time.monotonic() - began)
            return _told(503, code="silent")
        seconds = time.monotonic() - began
        log.info("%s, %d letters, %.2f s, %d bytes", language, len(line), seconds, len(sound))
        return 200, "audio/wav", sound

    def _asked(self, content: bytes) -> tuple[str, str]:
        match json.loads(content):
            case {"text": text, "language": str(language), **more} if not more:
                if language in self.server.voices:
                    return words_of(text), language
        raise ValueError("not a request")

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

    def _send(self, said: Said) -> None:
        status, kind, content = said
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        """What was asked is in the lines above, without an address."""


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with speaking("en", "fr") as voices:
        # Both speak once before: who answers is ready.
        for voice in voices.values():
            voice.say("Bonjour.")
        Server(("0.0.0.0", 8000), voices).serve_forever()
