"""The catalog of the product, without a database."""

from learniverse.actions.catalog import Catalog
from learniverse.bootstrap.catalog import create_catalog
from learniverse.modules.learners.public import Profiles, StartingPaces
from learniverse.modules.teachers.public import ChosenTeachers
from tests.fakes.chosen import SameTeacher
from tests.fakes.lesson import OneAttemptList, OneSession
from tests.fakes.oidc import PUBLIC
from tests.fakes.profiles import EveryProfile
from tests.fakes.starts import SameStart


def fake_catalog(
    profiles: Profiles | None = None, paces: StartingPaces | None = None, chosen: ChosenTeachers | None = None
) -> Catalog:
    return create_catalog(
        profiles or EveryProfile(),
        paces or SameStart(),
        chosen or SameTeacher(),
        OneSession(),
        OneAttemptList(),
        PUBLIC,
    )
