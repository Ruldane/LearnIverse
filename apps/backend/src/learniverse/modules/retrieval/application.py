"""A question is answered by words, then by meaning. Before that, a worker reads the meaning of each page."""

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.modules.operations.public import Job
from learniverse.modules.retrieval.domain import Answer
from learniverse.modules.retrieval.ports import Desk, Encoder, Search

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Finder:
    search: Search
    encoder: Encoder

    async def find(self, actor: Actor, profile_id: UUID, words: str) -> Answer:
        """Raise `NoWords`. Without the encoder, what holds the words is still found."""
        found = await self.search.pages(actor, profile_id, words)
        told = (found.found, found.more, found.unread)
        try:
            meaning = await self.encoder.question(words)
        except Unavailable as error:
            log.warning("only the words were searched: %s", error)
            return Answer(*told, perhaps=[], by_meaning=False, not_yet=0)
        close = await self.search.close(actor, profile_id, words, meaning)
        return Answer(*told, perhaps=close.pages, by_meaning=True, not_yet=close.not_yet)


def understanding[Effect](desk: Desk[Effect], encoder: Encoder) -> Callable[[Job], Awaitable[Effect]]:
    """What a worker does for a job that reads a meaning. Nothing is written before the job is finished."""

    async def work(job: Job) -> Effect:
        pages = await desk.open(job.actor, job.id, job.attempt)
        return desk.writing(job.id, [(page, await encoder.page(page.texts)) for page in pages])

    return work
