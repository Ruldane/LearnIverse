"""One voice: a program that stays, and says one sentence at a time. It is made again when it breaks."""

import contextlib
import os
import subprocess
import sys
import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from queue import Empty, SimpleQueue
from tempfile import TemporaryDirectory
from threading import Lock, Thread
from typing import IO, Self

COMMAND = (sys.executable, "-m", "piper_tts")
# ONNX Runtime, inside the program, sends reports of use to its maker unless this is set.
# This container has no way out either. This is the second lock.
SETTINGS = {"ORT_DISABLE_TELEMETRY": "1", "PYTHONUNBUFFERED": "1"}
DONE = b"INFO:__main__:Wrote "
# With two slow processors, the longest text takes nine seconds.
PATIENCE_S = 12.0
# A program takes 0.1 GB, 0.3 after a hundred passages of a lesson, and 0.5 more for one long sentence.
# It gives nothing back, so one that has grown is replaced. `mem_limit` holds both, one of them growing.
MOST_BYTES = 400_000_000


class Silent(Exception):
    """Nothing was said. The next sentence has a new program."""


class Voice:
    def __init__(
        self,
        language: str,
        command: Sequence[str] = COMMAND,
        patience_s: float = PATIENCE_S,
        *,
        most_bytes: int = MOST_BYTES,
        turn: Lock | None = None,
    ) -> None:
        self._command = [*command, "-m", f"/voices/{language}.onnx", "-d"]
        self._patience_s, self._most_bytes = patience_s, most_bytes
        self._program: subprocess.Popen[bytes] | None = None
        self._place: TemporaryDirectory[str] | None = None
        self._news: SimpleQueue[bool] = SimpleQueue()
        self.turn = turn or Lock()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.stop()

    @property
    def folder(self) -> Path | None:
        """Where the program writes a sound, in memory. It is empty between two sentences."""
        return Path(self._place.name) if self._place else None

    def held(self) -> int:
        """The memory of the program, in bytes."""
        if self._program is None:
            return 0
        pages = Path(f"/proc/{self._program.pid}/statm").read_text(encoding="ascii").split()[1]
        return int(pages) * os.sysconf("SC_PAGE_SIZE")

    def say(self, line: str) -> bytes:
        """A file of sound. Raise `Silent`."""
        end = time.monotonic() + self._patience_s
        if not self.turn.acquire(timeout=self._patience_s):
            raise Silent
        try:
            return self._said(line, end)
        except (OSError, Empty, ValueError):
            self._leave()
            # Without the cause: it could hold the words.
            raise Silent from None
        finally:
            self.turn.release()

    def stop(self) -> None:
        with self.turn:
            self._leave()

    def _said(self, line: str, end: float) -> bytes:
        orders, folder = self._ready()
        orders.write(line.encode() + b"\n")
        orders.flush()
        if not self._news.get(timeout=max(0, end - time.monotonic())):
            raise OSError("the program ended")
        [made] = folder.iterdir()
        sound = made.read_bytes()
        made.unlink()
        if self.held() > self._most_bytes:
            self._renew()
        return sound

    def _renew(self) -> None:
        self._leave()
        with contextlib.suppress(OSError):
            # At once, so that the next sentence does not wait for it. If it fails, that one tries again.
            self._start()

    def _ready(self) -> tuple[IO[bytes], Path]:
        if self._program is None or self._program.poll() is not None:
            self._leave()
            self._start()
        program, folder = self._program, self.folder
        if program is None or program.stdin is None or folder is None:
            raise OSError("no program")
        return program.stdin, folder

    def _start(self) -> None:
        self._place = TemporaryDirectory()
        self._program = subprocess.Popen(
            [*self._command, self._place.name],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            env={**os.environ, **SETTINGS},
        )
        self._news = SimpleQueue()
        Thread(target=_listen, args=(self._program.stderr, self._news), daemon=True).start()

    def _leave(self) -> None:
        program, place = self._program, self._place
        self._program = self._place = None
        if program:
            program.kill()
            program.wait()
            if program.stdin:
                with contextlib.suppress(OSError):
                    program.stdin.close()
        if place:
            place.cleanup()


@contextlib.contextmanager
def speaking(*languages: str, command: Sequence[str] = COMMAND) -> Iterator[dict[str, Voice]]:
    """These voices share one turn: two at once would need twice the memory, and would not be faster."""
    turn = Lock()
    voices = {language: Voice(language, command, turn=turn) for language in languages}
    try:
        yield voices
    finally:
        for voice in voices.values():
            voice.stop()


def _listen(messages: IO[bytes], news: SimpleQueue[bool]) -> None:
    """Only when a sentence is ready, and when the program ends. Its other messages can hold the words."""
    with messages:
        for message in messages:
            if message.startswith(DONE):
                news.put(True)
    news.put(False)
