"""What this module needs from the shared database layer. `entrypoints` provides it."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor


class Begin(Protocol):
    def __call__(self, actor: Actor | None = None, /) -> AbstractAsyncContextManager[AsyncConnection]:
        """One transaction for this person. Raise `Unavailable` when the database does not answer."""
        ...
