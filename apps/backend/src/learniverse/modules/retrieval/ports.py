"""What this module needs from outside. Every method can raise `Unavailable`."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.retrieval.domain import Close, Found, Meaning, Meanings, Page


class Search(Protocol):
    """For an adult and one of the children they see. A child, or somebody else, finds nothing."""

    async def pages(self, actor: Actor, profile_id: UUID, words: str) -> Found:
        """The pages that hold every word. Raise `NoWords`."""
        ...

    async def close(self, actor: Actor, profile_id: UUID, words: str, meaning: Meaning) -> Close:
        """The pages close to this meaning that do not hold every word. What is missing is asked for."""
        ...


class Encoder(Protocol):
    """It receives words and nothing about who wrote them."""

    async def question(self, words: str) -> Meaning: ...

    async def page(self, lines: Sequence[str]) -> Meanings: ...


class Desk[Effect](Protocol):
    """What a worker reaches, for the job that it holds."""

    async def open(self, actor: Actor, job_id: UUID, attempt: int, /) -> list[Page]:
        """The pages that still wait for this job. None when they were corrected or erased since."""
        ...

    def writing(self, job_id: UUID, read: Sequence[tuple[Page, Meanings]], /) -> Effect:
        """To do when the job is finished. A page that changed meanwhile is left alone."""
        ...
