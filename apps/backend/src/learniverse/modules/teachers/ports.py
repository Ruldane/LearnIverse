"""What this module needs from the outside."""

from typing import Protocol

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.teachers.domain import Teacher, TeacherId


class Teachers(Protocol):
    def all(self, language: Language) -> list[Teacher]:
        """Always in the same order."""
        ...


class ChosenTeachers(Protocol):
    """For the child who is learning. Both raise `NoActiveProfile`, and `Unavailable`."""

    async def of(self, actor: Actor) -> str | None:
        """None before a choice. It can be a teacher that no longer exists."""
        ...

    async def choose(self, actor: Actor, teacher: TeacherId) -> None: ...
