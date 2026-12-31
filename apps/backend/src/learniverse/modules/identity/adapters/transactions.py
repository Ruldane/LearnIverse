"""What this module needs from the shared database layer. `entrypoints` provides it."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncConnection


class Begin(Protocol):
    def __call__(self, user_id: UUID | None = None, /) -> AbstractAsyncContextManager[AsyncConnection]:
        """One transaction for this person. Raise `Unavailable` when the database does not answer."""
        ...
