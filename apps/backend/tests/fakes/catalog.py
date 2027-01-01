"""The catalog of the product, without a database."""

from learniverse.actions.catalog import Catalog
from learniverse.bootstrap.catalog import create_catalog
from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Profiles, StartingPaces
from learniverse.modules.lessons.public import AcceptedLessons
from learniverse.modules.safeguarding.public import Reason
from learniverse.modules.teachers.public import ChosenTeachers
from tests.fakes.chosen import SameTeacher
from tests.fakes.lesson import NoDraft, OneAttemptList, OneSession
from tests.fakes.oidc import PUBLIC
from tests.fakes.profiles import EveryProfile
from tests.fakes.starts import SameStart


class NoAlert:
    async def keep(self, actor: Actor, reason: Reason) -> None:
        """Nobody is told."""


def fake_catalog(
    profiles: Profiles | None = None,
    paces: StartingPaces | None = None,
    chosen: ChosenTeachers | None = None,
    accepted: AcceptedLessons | None = None,
) -> Catalog:
    return create_catalog(
        profiles or EveryProfile(),
        paces or SameStart(),
        chosen or SameTeacher(),
        OneSession(),
        OneAttemptList(),
        accepted or NoDraft(),
        NoAlert(),
        PUBLIC,
    )
