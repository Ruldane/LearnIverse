"""What this module needs from the shared database layer. `entrypoints` provides it."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncConnection


class Begin(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[AsyncConnection]:
        """One transaction for nobody: a source belongs to no family."""
        ...
