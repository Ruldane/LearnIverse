"""What this module needs from the outside."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor


@dataclass(frozen=True)
class Session:
    id: UUID
    # The last question for which the child asked for help before answering.
    help_turn: int | None = None
    ended: bool = False


class Sessions(Protocol):
    """Lessons of the child who is learning. Each method raises `NoActiveProfile`, and `Unavailable`."""

    async def open(self, actor: Actor) -> Session:
        """The one that is open, or a new one. Never two at the same time."""
        ...

    async def latest(self, actor: Actor) -> Session | None:
        """Open or ended. None before the first one."""
        ...

    async def hold(self, actor: Actor, session: UUID) -> Session | None:
        """Until the end of the transaction, nobody else answers. None when it is not open, or not theirs."""
        ...

    async def show_help(self, actor: Actor, session: UUID, turn: int) -> Session:
        """For a lesson that is held."""
        ...

    async def end(self, actor: Actor, session: UUID) -> None: ...
