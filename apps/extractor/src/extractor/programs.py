"""The programs that open a file. They are large, and the file may have been made to break them."""

import resource
import signal
import subprocess
from pathlib import Path
from typing import Literal

Code = Literal["locked", "too_many_pages", "too_slow", "unreadable"]

MEMORY_BYTES = 1_000_000_000
# For each program. A page takes a few seconds.
WORK_S = 120
FILE_BYTES = 100_000_000


class CannotRead(Exception):
    """Trying again would not help. The code is all that is said: a message could hold words of the page."""

    def __init__(self, code: Code) -> None:
        super().__init__(code)
        self.code: Code = code


def accept_limits() -> None:
    """For this process and for everything that it starts. Nobody can raise them again."""
    for what, most in (
        (resource.RLIMIT_AS, MEMORY_BYTES),
        (resource.RLIMIT_CPU, WORK_S),
        (resource.RLIMIT_FSIZE, FILE_BYTES),
        (resource.RLIMIT_CORE, 0),
    ):
        resource.setrlimit(what, (most, most))


def run(folder: Path, *command: str) -> str:
    """What the program says. The names of files are ours, never words of the sender."""
    done = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, check=False)
    if done.returncode == 0:
        return done.stdout.decode("utf-8", "replace")
    if done.returncode in (-signal.SIGXCPU, -signal.SIGKILL):
        raise CannotRead("too_slow")
    raise CannotRead("locked" if b"Incorrect password" in done.stderr else "unreadable")
