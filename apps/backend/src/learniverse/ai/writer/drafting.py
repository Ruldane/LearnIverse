"""What a worker does for a job that writes a lesson. Nothing is written before the job is finished."""

from collections.abc import Awaitable, Callable
from typing import Protocol

from learniverse.ai.context.compiler import Passage
from learniverse.ai.context.wanted import wanted
from learniverse.ai.gateway.contracts import Answer, Gateway, Order, OrderRefused
from learniverse.ai.writer.writing import NotWritten, Writer
from learniverse.kernel.errors import Unavailable
from learniverse.modules.lessons.public import Asked, DraftDesk, Facts, Kept
from learniverse.modules.operations.public import Job, JobRefused


class Receipts(Protocol):
    def step(self, job: Job, name: str, /) -> Gateway:
        """The gateway for one order of this job, whatever the number of attempts."""
        ...


def drafting[Effect](
    desk: DraftDesk[Effect], facts: Facts, receipts: Receipts, writer: Writer
) -> Callable[[Job], Awaitable[Effect]]:
    async def work(job: Job) -> Effect:
        gone, taken_back = JobRefused("draft_gone"), JobRefused("page_taken_back")
        asked = await desk.open(job.actor, job.id, job.attempt)
        if asked is None:
            raise gone
        if asked.pages is None:
            raise taken_back

        def step(name: str) -> Gateway:
            to = receipts.step(job, name)
            return _StillAgreed(to, desk, job, asked) if asked.pages else to

        want = wanted(asked.language, asked.pace, asked.first_help)
        passages = [Passage(f"fact:{one.name}", one.text) for one in facts.of(want.language)]
        passages += [Passage(f"page:{one.id}", one.text, "page") for one in asked.pages]
        told = await writer.write(step, want, passages, asked.recipient)
        if isinstance(told, NotWritten):
            if told.why == "unavailable":
                raise Unavailable("model")
            raise JobRefused(told.why)
        return desk.writing(job.id, Kept(told.lesson, told.model, told.prompt), gone, taken_back)

    return work


class _StillAgreed[Effect]:
    """Looks again just before each order: minutes can pass between two of them."""

    def __init__(self, to: Gateway, desk: DraftDesk[Effect], job: Job, asked: Asked) -> None:
        self._to, self._desk, self._job, self._asked = to, desk, job, asked

    async def ask(self, order: Order) -> Answer:
        if await self._desk.open(self._job.actor, self._job.id, self._job.attempt) != self._asked:
            raise JobRefused("page_taken_back")
        try:
            return await self._to.ask(order)
        except OrderRefused as refused:
            if refused.code == "another_recipient":
                raise JobRefused(refused.code) from None
            raise
