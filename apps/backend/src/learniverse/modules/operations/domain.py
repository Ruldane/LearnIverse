"""A job: long work that somebody asked for and that ends once."""

import re
from dataclasses import dataclass
from datetime import datetime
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


@dataclass(frozen=True)
class JobEvent:
    """One change of the state of a job. The numbers of a job have no hole."""

    number: int
    state: str
    attempt: int
    failure: str | None
    at: datetime


@dataclass(frozen=True)
class JobNews:
    """What happened after the last event that somebody saw. Nothing follows once the job is finished."""

    finished: bool
    events: tuple[JobEvent, ...]


class JobRefused(Exception):
    """The work cannot be done and trying again would not help. The code is kept, so it holds no free text."""

    def __init__(self, code: str) -> None:
        if not CODE.fullmatch(code):
            raise ValueError("a code, not a sentence")
        super().__init__(code)
        self.code = code
