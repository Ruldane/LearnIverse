"""What this module needs from the outside."""

from collections.abc import Sequence
from typing import Protocol

from learniverse.modules.sources.domain import Look, Source


class Registry(Protocol):
    def all(self) -> list[Source]:
        """Always in the same order, and every one respects the rules of the domain."""
        ...


class Looks(Protocol):
    async def all(self) -> dict[str, Look]:
        """The last answer of each site, by source. It can name one that left the registry."""
        ...


class LookDesk(Protocol):
    async def next(self, ids: Sequence[str]) -> str | None:
        """One of them that can be asked now. Nobody else receives it before a day has passed."""
        ...

    async def keep(self, id: str, sha256: str | None) -> None:
        """What was seen, or nothing when the site said that the page is gone. Then a week of peace."""
        ...


class Lookout(Protocol):
    async def look(self, url: str) -> str | None:
        """The digest of what is there, and None when the site says that it is gone.

        Raises `Unavailable` for everything that says nothing of the source.
        """
        ...
