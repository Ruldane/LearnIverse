"""What a worker, and a person who waits, need from the place that keeps the jobs."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.operations.domain import Job, JobNews, ModelCall, ModelResult


class JobQueue[Effect](Protocol):
    async def claim(self, kinds: Sequence[str], lease: float, /) -> Job | None:
        """The next job of these kinds. Nobody else gets it for `lease` seconds."""

    async def hold(self, job: Job, lease: float, /) -> bool:
        """Keep the job longer. False when another worker has it or when the person lost access."""

    async def finish(self, job: Job, effect: Effect, /) -> bool:
        """Write the effect and complete the job, both or none. False means that nothing was written."""

    async def give_up(self, job: Job, failure: str, retry_in: float | None, /) -> None:
        """End the attempt. Nothing happens when another worker has the job."""


class JobEvents(Protocol):
    async def since(self, actor: Actor, job: UUID, number: int, /) -> JobNews | None:
        """What happened after this number. None when this person has no such job."""


class ModelCalls(Protocol):
    async def open(self, job: Job, call: ModelCall, /) -> UUID | ModelResult:
        """Write it down, then it may be sent. What an attempt before got, when there was one.

        Raise `JobRefused` when a ceiling is reached, when the step asked something else, or without access.
        """

    async def close(self, job: Job, call: UUID, result: ModelResult, cost: int | None, /) -> None:
        """Once. The answer is kept until the job ends, for an attempt that would come after this one.

        Without a cost, an answer counts at the most that was written before.
        """
