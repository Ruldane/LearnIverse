"""What this module needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.learners.domain import (
    Allows,
    Brief,
    FollowedProgram,
    Microphone,
    Pace,
    Profile,
    SavedBrief,
    Subject,
    View,
    ViewWish,
    World,
)


class Profiles(Protocol):
    async def of(self, actor: Actor) -> list[Profile]:
        """For an adult, the profiles of the workspace, the oldest first. For a child, their own."""
        ...

    async def add(self, actor: Actor, alias: str) -> Profile:
        """Raise `AliasTaken` or `NoSuchSpace`. The nickname went through `clean_alias`."""
        ...


class Briefs(Protocol):
    """For an adult and one of the children they see. A child, or somebody else, finds nothing."""

    async def of(self, actor: Actor, profile_id: UUID) -> list[SavedBrief]:
        """One for each subject that has answers."""
        ...

    async def write(self, actor: Actor, profile_id: UUID, brief: Brief, after: UUID | None) -> SavedBrief:
        """`after` is the version that was read, None for a first answer. Raise `BriefChanged`."""
        ...

    async def erase(self, actor: Actor, profile_id: UUID, subject: Subject) -> None: ...


class FollowedPrograms(Protocol):
    """For an adult and one of the children they see. A child, or somebody else, finds nothing."""

    async def of(self, actor: Actor, profile_id: UUID) -> list[FollowedProgram]:
        """One for each subject that has an answer."""
        ...

    async def write(
        self, actor: Actor, profile_id: UUID, subject: Subject, follows: str, after: UUID | None
    ) -> FollowedProgram:
        """`after` is the version that was read, None for a first answer. Raise `ProgramChanged`."""
        ...

    async def erase(self, actor: Actor, profile_id: UUID, subject: Subject) -> None: ...


class StartingPaces(Protocol):
    """For the child who is learning. It serves the choice of an activity and is never shown to them."""

    async def of(self, actor: Actor, subject: Subject) -> Pace | None:
        """None when no adult said anything. Raise `NoActiveProfile`."""
        ...


class ChosenWorlds(Protocol):
    """For the child who is learning. Both raise `NoActiveProfile`."""

    async def of(self, actor: Actor) -> str | None:
        """None before a choice. It can be a place that no longer exists."""
        ...

    async def choose(self, actor: Actor, world: World) -> None: ...


class ChosenViews(Protocol):
    """For the child who is learning. Both raise `NoActiveProfile`."""

    async def of(self, actor: Actor) -> View: ...

    async def choose(self, actor: Actor, wish: ViewWish) -> None: ...


class Microphones(Protocol):
    """The adults of a family choose, for each child. Nothing is allowed before they do."""

    async def of(self, actor: Actor) -> list[Microphone]:
        """One for each child that this adult sees. None for a child."""
        ...

    async def choose(self, actor: Actor, profile_id: UUID, allows: Allows) -> Microphone | None:
        """None when this adult does not see this child. The same choice again changes nothing."""
        ...

    async def mine(self, actor: Actor) -> Allows:
        """For the child who is learning. Raise `NoActiveProfile`."""
        ...
