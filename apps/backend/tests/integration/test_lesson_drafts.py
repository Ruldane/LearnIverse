"""A draft of a lesson: asked by an adult, written once by a worker, hidden from the child."""

import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import text

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.lessons.adapters.drafts import PostgresDrafts
from learniverse.modules.lessons.public import Draft
from learniverse.modules.operations.public import SpendingLimits
from tests.integration.conftest import url
from tests.integration.draft_house import (
    BRIEF,
    CALLS,
    NOW,
    House,
)
from tests.integration.families import Families


@pytest.fixture
def house(migrated: str) -> House:
    return House(Families(migrated))


def test_a_draft_is_asked_written_and_kept(house: House) -> None:
    assert house.last() is None
    asked = house.ask()
    assert asked
    assert (asked.state, asked.failure, asked.lesson, asked.model) == ("queued", None, None, None)
    assert house.work()
    done = house.last()
    assert done
    assert done.lesson
    assert (done.id, done.state, done.failure, done.language) == (asked.id, "completed", None, "fr")
    assert (done.model, done.prompt) == ("fixture/1", "writer/1.2.0")
    assert [one.evidence for one in done.lesson.explanations] == [("fact:more-parts",)]
    assert [len(part.questions) for part in done.lesson.parts] == [5, 3]
    assert house.families.admin(CALLS) == ["writer/1.2.0 ok"]
    assert not house.work(), "nothing waits"


def test_asking_twice_gives_the_same_one(house: House) -> None:
    first = house.ask()
    assert first
    assert house.ask() == first
    house.work()
    again = house.ask(language="en")
    assert again
    assert (again.id, again.state, again.language) == (first.id, "completed", "fr")
    assert len(house.gateway.received) == 1


def test_two_adults_who_ask_together_get_the_same_one(house: House) -> None:
    async def together() -> list[Draft | None]:
        engine = async_engine(url("learniverse_app", house.families.database))
        drafts = PostgresDrafts(Transactions(engine), "fixture")
        try:
            return await asyncio.gather(*(drafts.ask(house.ana, house.leo, "fr") for _ in range(5)))
        finally:
            await engine.dispose()

    assert len({draft.id for draft in asyncio.run(together()) if draft}) == 1
    assert house.families.admin("SELECT count(*) FROM content.lesson_drafts") == [1]


def test_a_lesson_outlives_its_job_and_a_job_that_is_lost_is_a_failure(house: House) -> None:
    house.ask()
    house.families.admin("DELETE FROM ops.jobs")
    lost = house.last()
    assert lost
    assert (lost.state, lost.failure) == ("failed", "worker_lost")
    house.ask()
    house.work()
    house.families.admin("DELETE FROM ops.jobs")
    kept = house.last()
    assert kept
    assert kept.lesson
    assert (kept.state, kept.failure) == ("completed", None)


def test_a_worker_that_stops_after_the_answer_keeps_one_draft_and_pays_once(house: House) -> None:
    house.ask()
    house.die_after_the_answer()
    assert house.last().state == "running"  # type: ignore[union-attr]
    house.families.admin(NOW)
    assert house.work()
    done = house.last()
    assert done
    assert done.lesson
    assert len(house.gateway.received) == 1
    assert house.families.admin(CALLS) == ["writer/1.2.0 ok"]
    assert house.families.admin("SELECT count(*) FROM content.lesson_drafts") == [1]


def test_it_follows_what_the_adult_had_said_when_they_asked(house: House) -> None:
    house.families.admin(BRIEF, subject="mathematics", pace="rebuild", child=house.leo)
    house.families.admin(BRIEF, subject="french", pace="accelerate", child=house.leo)
    house.families.admin(BRIEF, subject="mathematics", pace="accelerate", child=house.zoe)
    house.ask()
    with house.families.api(house.families.ana, house.families.anas) as adult:
        adult.execute(text("UPDATE learn.briefs SET pace = 'accelerate', first_help = 'example'"))
    house.work()
    [order] = house.gateway.received
    assert "three explanations" in order.instructions
    assert "to imagine or to draw" in order.instructions


@pytest.mark.parametrize("change", ["paused = true", "until = current_date - 2"])
def test_it_follows_nothing_that_no_longer_counts(house: House, change: str) -> None:
    house.families.admin(BRIEF, subject="mathematics", pace="rebuild", child=house.leo)
    house.families.admin(f"UPDATE learn.briefs SET {change}")
    house.ask()
    assert house.families.admin("SELECT pace FROM content.lesson_drafts") == [None]
    assert house.families.admin("SELECT first_help FROM content.lesson_drafts") == [None]


def test_a_change_of_the_adult_between_two_attempts_changes_nothing(house: House) -> None:
    house.families.admin(BRIEF, subject="mathematics", pace="rebuild", child=house.leo)
    house.ask()
    house.die_after_the_answer()
    house.families.admin("DELETE FROM learn.briefs")
    house.families.admin(NOW)
    house.work()
    assert house.last().state == "completed"  # type: ignore[union-attr]


def test_a_child_and_another_family_find_nothing(house: House) -> None:
    house.ask()
    house.work()
    families = house.families
    for who in (
        Actor(families.ana, families.anas, house.leo),
        Actor(families.ben, families.bens),
        Actor(families.ben, families.anas),
    ):
        assert house.last(who=who) is None
        assert house.ask(who=who) is None
        with families.api(who.user_id, who.workspace_id, who.profile_id) as api:
            assert api.execute(text("SELECT count(*) FROM content.lesson_drafts")).scalar_one() == 0
    assert house.last(house.zoe) is None, "another child of the same family has another draft"
    assert families.admin("SELECT count(*) FROM content.lesson_drafts") == [1]


def test_a_child_of_another_family_has_no_draft(house: House) -> None:
    assert house.ask(house.bens_child) is None
    assert house.ask(uuid4()) is None
    assert not house.work(), "no job is left behind"


def test_a_failure_has_its_code_and_then_another_one_can_be_asked(house: House) -> None:
    first = house.ask()
    assert first
    house.work(SpendingLimits(family=0, everybody=0))
    failed = house.last()
    assert failed
    assert (failed.state, failed.failure, failed.lesson) == ("failed", "family_budget_spent", None)
    assert house.gateway.received == []
    second = house.ask()
    assert second
    assert second.id != first.id
    house.work()
    assert house.last().state == "completed"  # type: ignore[union-attr]


def test_a_gateway_that_is_away_is_asked_later(house: House) -> None:
    house.gateway.away = True
    house.ask()
    for state in ("queued", "queued", "failed"):
        house.families.admin(NOW)
        house.work()
        assert house.last().state == state  # type: ignore[union-attr]
    assert house.last().failure == "unavailable"  # type: ignore[union-attr]
    assert set(house.families.admin(CALLS)) == {"writer/1.2.0 unavailable"}


def test_a_person_who_lost_access_gets_no_draft(house: House) -> None:
    """In the middle: the model has answered, and nothing is kept."""
    house.ask()
    house.die_after_the_answer()
    house.families.admin("UPDATE iam.memberships SET revoked_at = now()")
    house.families.admin(NOW)
    house.work()
    assert house.families.admin("SELECT count(*) FROM content.lesson_drafts WHERE lesson IS NOT NULL") == [0]
    assert len(house.gateway.received) == 1


def test_a_draft_goes_with_the_child(house: House) -> None:
    house.ask()
    house.die_after_the_answer()
    house.families.admin("DELETE FROM learn.profiles WHERE id = :leo", leo=house.leo)
    house.families.admin(NOW)
    house.work()
    assert house.families.admin("SELECT count(*) FROM content.lesson_drafts") == [0]
    assert house.families.admin("SELECT failure FROM ops.jobs") == ["draft_gone"]


def test_a_child_who_is_erased_while_the_model_writes_gets_nothing(house: House) -> None:
    """The draft was opened, so only the writing can see that it is gone."""
    erase = "DELETE FROM learn.profiles WHERE id = :leo"
    house.gateway.during = lambda: house.families.admin(erase, leo=house.leo)
    house.ask()
    house.work()
    assert len(house.gateway.received) == 1
    assert house.families.admin("SELECT count(*) FROM content.lesson_drafts") == [0]
    assert house.families.admin("SELECT state || ' ' || failure FROM ops.jobs") == ["failed draft_gone"]
