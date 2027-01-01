"""What the roles of the worker and of the API reach of a draft, tried with the roles themselves."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.integration.draft_house import (
    FINISH,
    OPEN,
    WRITE,
    House,
)
from tests.integration.families import Families


@pytest.fixture
def house(migrated: str) -> House:
    return House(Families(migrated))


def test_the_worker_opens_and_writes_only_the_draft_of_its_job(house: House) -> None:
    families = house.families
    house.ask()
    job = house.claim().id
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    for who, attempt in (
        ((), 1),
        ((ben, bens), 1),
        ((ben, anas), 1),
        ((ana, anas, house.leo), 1),
        ((ana, anas), 2),
    ):
        with families.worker(*who) as worker:
            assert worker.execute(OPEN, {"job": job, "attempt": attempt}).all() == [], who
    said = {"job": job, "lesson": '{"objective": "a"}'}
    with families.worker(ana, anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).one() == ("fr", None, None, [])
        assert not worker.execute(WRITE, said).scalar_one(), "not finished"
        assert worker.execute(FINISH, {"job": job, "attempt": 1}).scalar_one()
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == []
    with families.worker(ben, bens) as worker:
        assert not worker.execute(WRITE, said).scalar_one()
    with families.worker(ana, anas) as worker:
        assert worker.execute(WRITE, said).scalar_one()
        assert not worker.execute(WRITE, said).scalar_one(), "twice"


def test_two_jobs_of_one_family_do_not_open_or_write_each_other(house: House) -> None:
    house.ask(house.leo, "fr")
    house.ask(house.zoe, "en")
    jobs = [house.claim().id, house.claim().id]
    with house.families.worker(house.ana.user_id, house.ana.workspace_id) as worker:
        opened = [worker.execute(OPEN, {"job": job, "attempt": 1}).all() for job in jobs]
        assert opened == [[("fr", None, None, [])], [("en", None, None, [])]]
        for job in jobs:
            worker.execute(FINISH, {"job": job, "attempt": 1})
        assert worker.execute(WRITE, {"job": jobs[0], "lesson": '{"objective": "a"}'}).scalar_one()
    written = "SELECT language FROM content.lesson_drafts WHERE lesson IS NOT NULL"
    assert house.families.admin(written) == ["fr"]


def test_the_worker_acts_for_who_asked_and_not_for_the_other_adult(house: House) -> None:
    families = house.families
    add = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :ben, 'guardian')"
    families.admin(add, space=families.anas, ben=families.ben)
    house.ask()
    job = house.claim().id
    with families.worker(families.ben, families.anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == []
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job, "attempt": 1})
    with families.worker(families.ben, families.anas) as worker:
        assert not worker.execute(WRITE, {"job": job, "lesson": '{"objective": "a"}'}).scalar_one()


@pytest.mark.parametrize("words", ["lesson = '{}'", "lesson = '{}', model = 'a'", "prompt = 'a'"])
def test_a_lesson_is_kept_with_who_wrote_it_or_not_at_all(house: House, words: str) -> None:
    house.ask()
    with pytest.raises(DBAPIError, match="violates check constraint"):
        house.families.admin(f"UPDATE content.lesson_drafts SET {words}")


@pytest.mark.parametrize("lesson", ["[]", '"text"', "null", '{"objective": "' + "a" * 20_000 + '"}'])
def test_what_is_kept_has_a_shape_and_a_size(house: House, lesson: str) -> None:
    house.ask()
    job = house.claim().id
    with (
        pytest.raises(DBAPIError),
        house.families.worker(house.ana.user_id, house.ana.workspace_id) as worker,
    ):
        worker.execute(FINISH, {"job": job, "attempt": 1})
        worker.execute(WRITE, {"job": job, "lesson": lesson})


@pytest.mark.parametrize(
    "attack",
    [
        "UPDATE content.lesson_drafts SET lesson = '{}'",
        "UPDATE content.lesson_drafts SET language = 'en'",
        "INSERT INTO content.lesson_drafts (workspace_id, id, profile_id, job_id, language, lesson)"
        " SELECT workspace_id, uuidv7(), profile_id, job_id, language, '{}' FROM content.lesson_drafts",
        "SELECT content.open_draft(uuidv7(), 1)",
        "SELECT content.write_draft(uuidv7(), '{}', 'a', 'b')",
        "SELECT content.keep_draft(uuidv7(), '{}', 'a', 'b')",
    ],
)
def test_the_api_cannot_write_a_lesson(house: House, attack: str) -> None:
    house.ask()
    who = (house.ana.user_id, house.ana.workspace_id)
    with pytest.raises(DBAPIError, match="permission denied"), house.families.api(*who) as api:
        api.execute(text(attack))


@pytest.mark.parametrize(
    "words", ["language = 'Leo is slow'", "pace = 'gifted'", "first_help = 'her mother'"]
)
def test_a_choice_is_never_a_text(house: House, words: str) -> None:
    house.ask()
    with pytest.raises(DBAPIError, match="violates check constraint"):
        house.families.admin(f"UPDATE content.lesson_drafts SET {words}")
