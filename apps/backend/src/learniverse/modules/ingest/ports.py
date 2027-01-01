"""What this module needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.domain.documents import Document, Examined, Kind
from learniverse.modules.ingest.domain.readings import Correction, Opened, Place, Reading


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


class Readings(Protocol):
    """For an adult and one of the children they see, like the shelf."""

    async def ask(self, actor: Actor, profile_id: UUID, document_id: UUID) -> Reading | None:
        """The last one, or a new one when there is none or when it failed. None without the document."""
        ...

    async def last(self, actor: Actor, profile_id: UUID, document_id: UUID) -> Reading | None: ...

    async def picture(
        self, actor: Actor, profile_id: UUID, document_id: UUID, reading_id: UUID, page: int, /
    ) -> bytes | None:
        """A JPEG. None when this page has no picture of its own."""
        ...

    async def correct(
        self, actor: Actor, place: Place, words: str | None, after: UUID | None, /
    ) -> Correction:
        """`after` is the version that this person was reading, None when nobody had corrected the line.

        The same words sent again give the same answer. Raise `LineChanged` or `NoSuchLine`.
        """
        ...


class Extractor(Protocol):
    async def read(self, kind: Kind, content: bytes, /) -> Opened:
        """The lines of each page, and a picture of it when a browser cannot show it. Raise `CannotRead`."""
        ...


class Desk[Effect](Protocol):
    """Where a worker finds the document of the job that it holds, and leaves its text. Nothing else."""

    async def open(self, actor: Actor, job_id: UUID, attempt: int, /) -> tuple[Kind, bytes] | None:
        """None when the document was erased, or when the job is no longer held."""
        ...

    def writing(self, job_id: UUID, opened: Opened, gone: Exception, /) -> Effect:
        """It raises `gone` when the document was erased while it was read."""
        ...
