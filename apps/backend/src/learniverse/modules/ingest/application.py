"""A document is examined, then kept."""

import asyncio
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.domain.documents import Document, Kind, examine
from learniverse.modules.ingest.ports import Shelf


async def receive(shelf: Shelf, actor: Actor, profile_id: UUID, kind: Kind, content: bytes) -> Document:
    """Raise `Refused` or `NoRoom`."""
    # Beside the other requests: reading 50 MB takes a moment.
    examined = await asyncio.to_thread(examine, kind, content)
    return await shelf.add(actor, profile_id, examined)
