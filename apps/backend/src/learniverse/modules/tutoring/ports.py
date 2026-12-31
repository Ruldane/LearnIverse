"""What this module needs from the outside."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor


class Sessions(Protocol):
    """Lessons of the child who is learning. Each method raises `NoActiveProfile`, and `Unavailable`."""

    async def open(self, actor: Actor) -> UUID:
        """The one that is open, or a new one. Never two at the same time."""
        ...

    async def latest(self, actor: Actor) -> UUID | None:
        """Open or ended. None before the first one."""
        ...

    async def hold(self, actor: Actor, session: UUID) -> bool:
        """Until the end of the transaction, nobody else answers. False when it is not open, or not theirs."""
        ...

    async def end(self, actor: Actor, session: UUID) -> None: ...
