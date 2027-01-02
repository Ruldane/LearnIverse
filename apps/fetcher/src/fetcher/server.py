"""Receives one address, gives back what is there. It opens nothing itself: each one has its own process."""

import hashlib
import json
import logging
import os
import signal
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Any

from fetcher.visit import ANSWER, AS_ROBOT, ENDS

# In letters an address is shorter. In bytes, a letter takes four at most.
MOST_BYTES = 8000
# A booklet of 50 MB on a slow line. After this, nobody is helped by waiting more.
DEADLINE_S = 60.0
PATIENCE_S = 10.0
VISIT = (sys.executable, "-m", "fetcher.visit")
log = logging.getLogger(__name__)


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        *,
        way_out: bool,
        deadline_s: float = DEADLINE_S,
        program: Sequence[str] = VISIT,
    ) -> None:
        super().__init__(address, Handler)
        self.way_out, self.deadline_s, self.program = way_out, deadline_s, program
        self.place = Lock()

    def handle_error(self, request: Any, client_address: Any) -> None:
        # Only the kind of error: its text could hold an address.
        log.warning("request broke: %s", type(sys.exception()).__name__)


class Handler(BaseHTTPRequestHandler):
    server: Server
    timeout = PATIENCE_S

    def do_GET(self) -> None:
        self._say(*((200, "ready") if self.path == "/health" else (404, "unknown")))

    def do_POST(self) -> None:
        size = self.headers.get("Content-Length", "")
        if self.path not in ("/open", "/look"):
            self._say(404, "unknown")
        elif not self.server.way_out:
            self._say(403, "closed")
        elif not size.isdecimal() or int(size) > MOST_BYTES:
            self._say(422, "not_an_address")
        else:
            # Before a place is taken: who sends slowly keeps nobody waiting.
            self._open(self.rfile.read(int(size)), as_robot=self.path == "/look")

    def _open(self, address: bytes, *, as_robot: bool) -> None:
        if not self.server.place.acquire(blocking=False):
            return self._say(503, "busy")
        try:
            status, said = self._visit(address, as_robot)
        finally:
            self.server.place.release()
        # After the place is free: who has an answer may ask again at once.
        self._send(status, said)

    def _visit(self, address: bytes, as_robot: bool) -> tuple[int, bytes]:
        began = time.monotonic()
        code = "opened"
        with TemporaryDirectory(ignore_cleanup_errors=True) as name:
            answer = Path(name) / ANSWER
            end = self._run(address, Path(name), [AS_ROBOT] if as_robot else [])
            if end == 0 and answer.is_file():
                said = answer.read_bytes()
            else:
                code = "too_slow" if end is None else ENDS.get(end, "unreachable")
                said = b""
        log.info("%d bytes, %.1f s: %s", len(said), time.monotonic() - began, code)
        if code != "opened":
            return 422, _said(code)
        return 200, _digest(said) if as_robot else said

    def _run(self, address: bytes, folder: Path, how: Sequence[str]) -> int | None:
        """How it ended. None when it was stopped."""
        visitor = _start([*self.server.program, *how], folder)
        try:
            visitor.communicate(address, timeout=self.server.deadline_s)
            return visitor.returncode
        except subprocess.TimeoutExpired:
            return None
        finally:
            with suppress(ProcessLookupError):
                os.killpg(visitor.pid, signal.SIGKILL)
            visitor.wait()

    def _say(self, status: int, code: str) -> None:
        self._send(status, _said(code))

    def _send(self, status: int, said: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(said)))
        self.end_headers()
        self.wfile.write(said)

    def log_message(self, format: str, *args: object) -> None:
        """What was asked is in the lines above, without the address."""


def _said(code: str) -> bytes:
    return json.dumps({"code": code}).encode()


def _digest(said: bytes) -> bytes:
    """Of the file, or of the words of a web page. What a robot saw goes no further than this process."""
    _, _, content = said.partition(b"\n")
    return json.dumps({"sha256": hashlib.sha256(content).hexdigest()}).encode()


def _start(program: Sequence[str], folder: Path) -> subprocess.Popen[bytes]:
    """In a group of its own, without the settings of this process, and with its folder as its home."""
    settings = {name: os.environ[name] for name in ("PATH", "PYTHONPATH") if name in os.environ}
    return subprocess.Popen(
        program,
        cwd=folder,
        env=settings | {"LANG": "C.UTF-8", "HOME": str(folder), "TMPDIR": str(folder)},
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def from_environment(settings: Mapping[str, str]) -> bool:
    """Closed when nobody says anything. A word that is not known is a mistake, not an open door."""
    said = settings.get("WAY_OUT", "closed")
    if said not in ("open", "closed"):
        sys.exit("WAY_OUT must be open or closed")
    return said == "open"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    Server(("0.0.0.0", 8000), way_out=from_environment(os.environ)).serve_forever()
