"""A job: long work that somebody asked for and that ends once."""

import re
from dataclasses import dataclass
from uuid import UUID

from learniverse.kernel.access import Actor

CODE = re.compile(r"[a-z][a-z0-9_]{0,63}")


@dataclass(frozen=True)
class Job:
    """What a worker holds. `attempt` proves that the worker is not an old one."""

    id: UUID
    actor: Actor
    kind: str
    target: UUID
    attempt: int


class JobRefused(Exception):
    """The work cannot be done and trying again would not help. The code is kept, so it holds no free text."""

    def __init__(self, code: str) -> None:
        if not CODE.fullmatch(code):
            raise ValueError("a code, not a sentence")
        super().__init__(code)
        self.code = code
