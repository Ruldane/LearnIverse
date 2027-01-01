"""What a worker does for a job that writes a lesson. Nothing is written before the job is finished."""

from collections.abc import Awaitable, Callable
from typing import Protocol

from learniverse.ai.context.compiler import Passage
from learniverse.ai.context.wanted import wanted
from learniverse.ai.gateway.contracts import Gateway
from learniverse.ai.writer.writing import NotWritten, Writer
from learniverse.kernel.errors import Unavailable
from learniverse.modules.lessons.public import DraftDesk, Facts, Kept
from learniverse.modules.operations.public import Job, JobRefused


class Receipts(Protocol):
    def step(self, job: Job, name: str, /) -> Gateway:
        """The gateway for one order of this job, whatever the number of attempts."""
        ...


def drafting[Effect](
    desk: DraftDesk[Effect], facts: Facts, receipts: Receipts, writer: Writer
) -> Callable[[Job], Awaitable[Effect]]:
    async def work(job: Job) -> Effect:
        gone = JobRefused("draft_gone")
        asked = await desk.open(job.actor, job.id, job.attempt)
        if asked is None:
            raise gone
        want = wanted(asked.language, asked.pace, asked.first_help)
        passages = [Passage(f"fact:{one.name}", one.text) for one in facts.of(want.language)]
        told = await writer.write(lambda name: receipts.step(job, name), want, passages)
        if isinstance(told, NotWritten):
            if told.why == "unavailable":
                raise Unavailable("model")
            raise JobRefused(told.why)
        return desk.writing(job.id, Kept(told.lesson, told.model, told.prompt), gone)

    return work
