"""A document is examined, then kept. A worker has it read, or brings it from an address."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.domain.addresses import CannotOpen, Fetched
from learniverse.modules.ingest.domain.documents import LARGEST, Document, Examined, Kind, examine
from learniverse.modules.ingest.domain.readings import CannotRead
from learniverse.modules.ingest.domain.refusals import Refused
from learniverse.modules.ingest.ports import Desk, Extractor, Fetcher, ImportDesk, Shelf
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


def importing[Effect](desk: ImportDesk[Effect], fetcher: Fetcher) -> Callable[[Job], Awaitable[Effect]]:
    """What a worker does for a job that opens an address. The door is read just before the address leaves."""

    async def work(job: Job) -> Effect:
        asked = await desk.open(job.actor, job.id, job.attempt)
        if asked is None:
            raise JobRefused("import_gone")
        address, opens = asked
        if opens == "closed":
            raise JobRefused("web_closed")
        try:
            fetched = await fetcher.open(address)
            examined = await asyncio.to_thread(_examined, fetched)
        except (CannotOpen, Refused) as refusal:
            raise JobRefused(refusal.code) from None
        return desk.keeping(job.id, fetched.address, examined, JobRefused)

    return work


def _examined(fetched: Fetched) -> Examined:
    """Like a file that an adult sends."""
    for kind, most in LARGEST.items():
        if fetched.kind == kind:
            if len(fetched.content) > most:
                raise CannotOpen("too_large")
            return examine(kind, fetched.content)
    raise CannotOpen("web_page" if fetched.kind == "text/html" else "unknown_type")
