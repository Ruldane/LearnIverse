"""What this module needs from the outside."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from learniverse.kernel.access import Actor


@dataclass(frozen=True)
class Session:
    id: UUID
    # The last question for which the child asked for help before answering.
    help_turn: int | None = None
    ended: bool = False
    # The accepted lesson that it follows. None for the written one.
    draft: UUID | None = None
    # The written one that it follows. A name that this release does not know comes from a later one.
    path: str = "unit_fractions"


class Sessions(Protocol):
    """Lessons of the child who is learning. Each method raises `NoActiveProfile`, and `Unavailable`."""

    async def open(self, actor: Actor, draft: UUID | None, path: str) -> Session:
        """The one that is open, or a new one on this lesson or this path. Never two at the same time."""
        ...

    async def latest(self, actor: Actor) -> Session | None:
        """Open or ended. None before the first one."""
        ...

    async def hold(self, actor: Actor, session: UUID) -> Session | None:
        """Until the end of the transaction, nobody else answers. None when it is not open, or not theirs."""
        ...

    async def show_help(self, actor: Actor, session: UUID, turn: int) -> None:
        """For a lesson that is held."""
        ...

    async def end(self, actor: Actor, session: UUID) -> None: ...


@dataclass(frozen=True)
class PastSession:
    session: Session
    started_at: datetime


@dataclass(frozen=True)
class EndedSession:
    session: Session
    ended_at: datetime


class PastSessions(Protocol):
    """For an adult and one child of their family, or for this child. Nothing for anybody else."""

    async def last_of(self, actor: Actor, profile_id: UUID) -> list[PastSession]:
        """The last five, the newest first."""
        ...

    async def ended_of(self, actor: Actor, profile_id: UUID) -> list[EndedSession]:
        """The last fifty that ended, the oldest first."""
        ...


# The child touches a sentence. No word of a child is kept.
type What = Literal["words", "drawing", "judged", "other"]


@dataclass(frozen=True)
class Trouble:
    """Something that looked wrong to the child, and the question that they had in front of them."""

    turn: int
    first: int
    second: int
    what: What


class Troubles(Protocol):
    async def keep(self, actor: Actor, session: UUID, trouble: Trouble) -> None:
        """For the child of this lesson. The same one twice is kept once."""
        ...

    async def of_sessions(
        self, actor: Actor, profile_id: UUID, sessions: Sequence[UUID]
    ) -> Mapping[UUID, Sequence[Trouble]]:
        """For an adult and one child of their family. A lesson without any is left out."""
        ...
