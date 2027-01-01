"""A document is examined, then kept. Later a worker has it read."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.domain.documents import Document, Kind, examine
from learniverse.modules.ingest.domain.readings import CannotRead
from learniverse.modules.ingest.ports import Desk, Extractor, Shelf
from learniverse.modules.operations.public import Job, JobRefused


async def receive(shelf: Shelf, actor: Actor, profile_id: UUID, kind: Kind, content: bytes) -> Document:
    """Raise `Refused` or `NoRoom`."""
    # Beside the other requests: reading 50 MB takes a moment.
    examined = await asyncio.to_thread(examine, kind, content)
    return await shelf.add(actor, profile_id, examined)


def reading[Effect](desk: Desk[Effect], extractor: Extractor) -> Callable[[Job], Awaitable[Effect]]:
    """What a worker does for a job that reads a document. Nothing is written before the job is finished."""

    async def work(job: Job) -> Effect:
        gone = JobRefused("document_gone")
        document = await desk.open(job.actor, job.id, job.attempt)
        if document is None:
            raise gone
        try:
            opened = await extractor.read(*document)
        except CannotRead as refusal:
            raise JobRefused(refusal.code) from None
        return desk.writing(job.id, opened, gone)

    return work
