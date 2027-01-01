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


@dataclass(frozen=True)
class ModelCall:
    """What is written before a model is asked. `digest` stands for the words, which are not kept."""

    step: str
    digest: str
    purpose: str
    prompt: str
    most_tokens: int
    most_cost: int


@dataclass(frozen=True)
class ModelResult:
    """What came back. Without tokens, nothing was done (`unavailable`) or nobody knows (`unknown`)."""

    outcome: str
    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    answer: str | None = None


@dataclass(frozen=True)
class SpendingLimits:
    """In millionths of a dollar, for the last 24 hours: one family, and all of them together."""

    family: int
    everybody: int


class JobRefused(Exception):
    """The work cannot be done and trying again would not help. The code is kept, so it holds no free text."""

    def __init__(self, code: str) -> None:
        if not CODE.fullmatch(code):
            raise ValueError("a code, not a sentence")
        super().__init__(code)
        self.code = code
