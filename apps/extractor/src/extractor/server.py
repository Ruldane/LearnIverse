"""Receives one file, gives back its text. It opens nothing itself: each document has its own process."""

import json
import logging
import os
import select
import signal
import socket
import subprocess
import sys
import time
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Any

from extractor.reading import ANSWER, DOCUMENT, ENDS

MOST_BYTES = 50_000_000
# The application refuses more.
MOST_SAID = 10_000_000
KINDS = ("image/jpeg", "image/png", "application/pdf")
# A booklet of 150 scanned pages takes minutes. After this, nobody is helped by waiting more.
DEADLINE_S = 900.0
# To receive a file from the next process on the same computer.
PATIENCE_S = 30.0
PIECE = 1 << 20
log = logging.getLogger(__name__)


class Gone(Exception):
    """Nobody waits for the answer any more."""


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self, address: tuple[str, int], *, deadline_s: float = DEADLINE_S, patience_s: float = PATIENCE_S
    ) -> None:
        super().__init__(address, Handler)
        self.deadline_s, self.patience_s = deadline_s, patience_s
        self.place = Lock()

    def handle_error(self, request: Any, client_address: Any) -> None:
        # Only the kind of error: its text could come from a document.
        log.warning("request broke: %s", type(sys.exception()).__name__)


class Handler(BaseHTTPRequestHandler):
    server: Server

    def do_GET(self) -> None:
        self._say(*((200, {}) if self.path == "/health" else (404, {"code": "unknown"})))

    def do_POST(self) -> None:
        kind, size = self.headers.get("Content-Type", ""), self.headers.get("Content-Length", "")
        if self.path != "/read":
            self._say(404, {"code": "unknown"})
        elif kind not in KINDS:
            self._say(415, {"code": "unknown_type"})
        elif not size.isdecimal() or int(size) > MOST_BYTES:
            self._say(413, {"code": "too_large"})
        elif not self.server.place.acquire(blocking=False):
            self._say(503, {"code": "busy"})
        else:
            try:
                answer = self._read(kind, int(size))
            finally:
                self.server.place.release()
            # After the place is free: who has an answer may ask again at once.
            if answer:
                self._send(*answer)

    def _read(self, kind: str, size: int) -> tuple[int, bytes] | None:
        began = time.monotonic()
        with TemporaryDirectory(ignore_cleanup_errors=True) as name:
            folder = Path(name)
            try:
                self._receive(folder / DOCUMENT, size)
                status, said = self._answer(folder, kind, began + self.server.deadline_s)
            except (Gone, OSError) as stopped:
                log.info(
                    "%s, %d bytes, %.1f s: %s", kind, size, time.monotonic() - began, type(stopped).__name__
                )
                return None
        code = "read" if status == 200 else json.loads(said)["code"]
        log.info("%s, %d bytes, %.1f s: %s", kind, size, time.monotonic() - began, code)
        return status, said

    def _receive(self, path: Path, size: int) -> None:
        end = time.monotonic() + self.server.patience_s
        self.connection.settimeout(self.server.patience_s)
        with path.open("wb") as document:
            while size:
                piece = self.rfile.read1(min(size, PIECE))
                if not piece or time.monotonic() > end:
                    raise Gone
                document.write(piece)
                size -= len(piece)

    def _answer(self, folder: Path, kind: str, end: float) -> tuple[int, bytes]:
        code = "unreadable"
        reader = _start(folder, kind)
        try:
            while reader.poll() is None:
                if time.monotonic() > end:
                    return 422, _said("too_slow")
                self._still_there()
            code = ENDS.get(reader.returncode, code)
            if reader.returncode == 0:
                with (folder / ANSWER).open("rb") as answer:
                    said = answer.read(MOST_SAID + 1)
                if len(said) <= MOST_SAID:
                    return 200, said
            return 422, _said(code)
        finally:
            # The whole group, also after a good end: nothing started by a document goes on.
            with suppress(ProcessLookupError):
                os.killpg(reader.pid, signal.SIGKILL)
            reader.wait()

    def _still_there(self) -> None:
        """Wait a moment, and notice that the other side left."""
        readable, _, _ = select.select([self.connection], [], [], 0.05)
        if readable:
            if not self.connection.recv(1, socket.MSG_PEEK):
                raise Gone
            time.sleep(0.05)

    def _say(self, status: int, said: dict[str, str]) -> None:
        self._send(status, json.dumps(said).encode())

    def _send(self, status: int, said: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(said)))
        self.end_headers()
        self.wfile.write(said)

    def log_message(self, format: str, *args: object) -> None:
        """What was asked is in the lines above, without an address."""


def _said(code: str) -> bytes:
    return json.dumps({"code": code}).encode()


def _start(folder: Path, kind: str) -> subprocess.Popen[bytes]:
    """In a group of its own, without the settings of this process, and with its folder as its home."""
    settings = {name: os.environ[name] for name in ("PATH", "PYTHONPATH") if name in os.environ}
    settings |= {"LANG": "C.UTF-8", "HOME": str(folder), "TMPDIR": str(folder), "OMP_THREAD_LIMIT": "1"}
    return subprocess.Popen(
        [sys.executable, "-m", "extractor.reading", kind],
        cwd=folder,
        env=settings,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    Server(("0.0.0.0", 8000)).serve_forever()
