"""The catalog of the product, without a database."""

from collections.abc import Sequence
from uuid import UUID

from learniverse.actions.catalog import Catalog
from learniverse.bootstrap.catalog import create_catalog
from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Profiles, StartingPaces, View, ViewWish, World
from learniverse.modules.lessons.public import AcceptedLessons
from learniverse.modules.safeguarding.public import Reason
from learniverse.modules.teachers.public import ChosenTeachers
from learniverse.modules.tutoring.public import SkillMemory, Trouble
from tests.fakes.chosen import SameTeacher
from tests.fakes.lesson import NoDraft, OneAttemptList, OneProblemList, OneSession
from tests.fakes.oidc import PUBLIC
from tests.fakes.profiles import EveryProfile
from tests.fakes.starts import SameStart


class AtTheHarbour:
    async def of(self, actor: Actor) -> str | None:
        return "harbour"

    async def choose(self, actor: Actor, world: World) -> None:
        """It stays there."""


class AsUsual:
    async def of(self, actor: Actor) -> View:
        return View()

    async def choose(self, actor: Actor, wish: ViewWish) -> None:
        """It stays as usual."""


class NoAlert:
    async def keep(self, actor: Actor, reason: Reason) -> None:
        """Nobody is told."""


class NoTrouble:
    async def keep(self, actor: Actor, session: UUID, trouble: Trouble) -> None:
        """Nobody reads it."""

    async def of_sessions(
        self, actor: Actor, profile_id: UUID, sessions: Sequence[UUID]
    ) -> dict[UUID, list[Trouble]]:
        return {}


def fake_catalog(
    profiles: Profiles | None = None,
    paces: StartingPaces | None = None,
    chosen: ChosenTeachers | None = None,
    accepted: AcceptedLessons | None = None,
) -> Catalog:
    sessions, attempts = OneSession(), OneAttemptList()
    return create_catalog(
        profiles or EveryProfile(),
        paces or SameStart(),
        chosen or SameTeacher(),
        AtTheHarbour(),
        AsUsual(),
        sessions,
        attempts,
        OneProblemList(),
        accepted or NoDraft(),
        NoAlert(),
        NoTrouble(),
        sessions,
        SkillMemory(sessions, attempts),
        PUBLIC,
    )
