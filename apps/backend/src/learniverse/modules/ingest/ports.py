"""What this module needs from outside. Every method can raise `Unavailable`."""

from collections.abc import Callable
from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.ingest.domain.addresses import Door, Fetched, Import, Opens
from learniverse.modules.ingest.domain.documents import Document, Examined, Kind
from learniverse.modules.ingest.domain.readings import Correction, Opened, Place, Reading
from learniverse.modules.ingest.domain.searches import Candidate, OurWords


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


class Doors(Protocol):
    """What the adults of a family let leave to the web."""

    async def of(self, actor: Actor, /) -> Door | None:
        """None for somebody who is not an adult of this space."""
        ...

    async def choose(self, actor: Actor, opens: Opens, /) -> Door | None:
        """The same choice again is not a change."""
        ...


class Imports(Protocol):
    """For an adult and one of the children they see, like the shelf."""

    async def ask(self, actor: Actor, profile_id: UUID, address: str, /) -> Import:
        """The one that still waits for this address, or a new one. Raise `WebClosed` or `TooManyToday`."""
        ...

    async def of(self, actor: Actor, profile_id: UUID, /) -> list[Import]:
        """The newest first."""
        ...

    async def forget(self, actor: Actor, profile_id: UUID, import_id: UUID, /) -> None:
        """Nothing happens when it has a document: it goes with it."""
        ...


class Fetcher(Protocol):
    async def open(self, address: str, /) -> Fetched:
        """Raise `CannotOpen`."""
        ...


class SearchWords(Protocol):
    def all(self) -> OurWords: ...


class SearchDesk(Protocol):
    async def count(self, actor: Actor, /) -> None:
        """One more leaves. Raise `NoSuchSpace`, `SearchClosed` or `TooManyToday`, and then none does."""
        ...


class Engine(Protocol):
    @property
    def name(self) -> str: ...

    async def find(self, words: str, language: Language, /) -> list[Candidate]:
        """Once, and as the engine says it. None is only for an engine that found nothing."""
        ...


class ImportDesk[Effect](Protocol):
    """Where a worker finds the address of the job that it holds, and leaves what came."""

    async def open(self, actor: Actor, job_id: UUID, attempt: int, /) -> tuple[str, Opens] | None:
        """The address, and how the door stands now. None when it was forgotten, or the job is not held."""
        ...

    def keeping(
        self, job_id: UUID, address: str, examined: Examined, refused: Callable[[str], Exception], /
    ) -> Effect:
        """It raises `refused` with a code when the door was closed meanwhile, or there is no room."""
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
