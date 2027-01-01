"""What this module needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.retrieval.domain import Found


class Search(Protocol):
    """For an adult and one of the children they see. A child, or somebody else, finds nothing."""

    async def pages(self, actor: Actor, profile_id: UUID, words: str) -> Found:
        """The pages that hold every word. Raise `NoWords`."""
        ...
