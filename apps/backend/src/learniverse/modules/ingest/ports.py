"""What this module needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.domain.documents import Document, Examined, Kind


class Shelf(Protocol):
    """For an adult and one of the children they see. A child, or somebody else, finds nothing."""

    async def add(self, actor: Actor, profile_id: UUID, examined: Examined) -> Document:
        """The one that is there already when it is the same. Raise `NoRoom`."""
        ...

    async def of(self, actor: Actor, profile_id: UUID) -> list[Document]:
        """The newest first."""
        ...

    async def content(
        self, actor: Actor, profile_id: UUID, document_id: UUID
    ) -> tuple[Kind, bytes] | None: ...

    async def erase(self, actor: Actor, profile_id: UUID, document_id: UUID) -> None: ...
