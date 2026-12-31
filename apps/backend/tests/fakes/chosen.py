"""Every child has the same teacher, or none."""

from learniverse.kernel.access import Actor
from learniverse.modules.teachers.public import TeacherId


class SameTeacher:
    def __init__(self, name: str | None = None) -> None:
        self._name = name

    async def of(self, actor: Actor) -> str | None:
        return self._name

    async def choose(self, actor: Actor, teacher: TeacherId) -> None:
        self._name = teacher
