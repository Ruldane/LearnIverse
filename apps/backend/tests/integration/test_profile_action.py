"""`profile_get` on the real tables, with the role of the API."""

import asyncio
from uuid import UUID

import pytest
from sqlalchemy import text

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.bootstrap.catalog import create_catalog
from learniverse.kernel.access import Actor
from learniverse.modules.learners.adapters.profiles import PostgresProfiles
from tests.fakes.actions import Receipts, Trace
from tests.fakes.chosen import SameTeacher
from tests.fakes.starts import SameStart
from tests.integration.conftest import url
from tests.integration.families import Families


def get(families: Families, *who: UUID) -> dict[str, object] | str:
    """The result, or the code of the refusal."""

    async def call() -> dict[str, object]:
        engine = async_engine(url("learniverse_app", families.database))
        try:
            dispatcher = Dispatcher(
                create_catalog(PostgresProfiles(Transactions(engine)), SameStart(), SameTeacher()),
                Trace(),
                Receipts(),
            )
            caller = Caller(Actor(*who), frozenset({"profile:read"}), "http")
            return (await dispatcher.invoke(caller, "profile_get", {})).model_dump()
        finally:
            await engine.dispose()

    try:
        return asyncio.run(call())
    except ActionRefused as refused:
        return refused.code


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


def child(families: Families, adult: UUID, space: UUID, alias: str) -> UUID:
    add = text("INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id")
    with families.api(adult, space) as connection:
        found: UUID = connection.execute(add, {"space": space, "alias": alias}).scalar_one()
        return found


def test_each_child_reads_their_own_profile_only(families: Families) -> None:
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    leo, mia = child(families, ana, anas, "Léo"), child(families, ana, anas, "Mia")
    zoe = child(families, ben, bens, "Zoe")

    assert get(families, ana, anas, leo) == {"alias": "Léo"}
    assert get(families, ana, anas, mia) == {"alias": "Mia"}
    assert get(families, ben, bens, zoe) == {"alias": "Zoe"}
    # An adult reads no profile this way, and nobody enters another family.
    assert get(families, ana, anas) == "no_active_profile"
    assert get(families, ana, bens, zoe) == "no_active_profile"
    assert get(families, ana, anas, zoe) == "no_active_profile"


def test_a_deleted_profile_or_a_removed_adult_ends_the_access(families: Families) -> None:
    leo, mia = (child(families, families.ana, families.anas, alias) for alias in ("Leo", "Mia"))
    families.admin("DELETE FROM learn.profiles WHERE id = :leo", leo=leo)
    assert get(families, families.ana, families.anas, leo) == "no_active_profile"

    families.admin("UPDATE iam.memberships SET revoked_at = now() WHERE user_id = :ana", ana=families.ana)
    assert get(families, families.ana, families.anas, mia) == "no_active_profile"
