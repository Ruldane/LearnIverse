"""The passages in the tables: who reaches them, who writes them, and for which text."""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.migrations import upgrade
from tests.integration.conftest import connect
from tests.integration.families import Families
from tests.integration.test_search_rows import CORRECT, add

NUMBERS = json.dumps([0.0625] * 256)
PASSAGES = json.dumps([{"first": 0, "last": 1, "vector": NUMBERS}])
CLAIM = text("SELECT id, workspace_id, attempt FROM ops.claim_job(ARRAY['read_meaning'], 60)")
OPEN = text("SELECT reading_id, page, lines, texts FROM search.open_pages(:job, :attempt)")
FINISH = text("SELECT ops.finish_job(:job, 1)")
WRITE = text("SELECT search.write_meaning(:job, :reading, :page, 's/1', cast(:passages AS jsonb))")
SEEN = text("SELECT page, number, first_line, last_line FROM search.passages")
ASK = text("SELECT search.ask_meaning(:profile, 's/1')")


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


@pytest.fixture
def reading(families: Families) -> UUID:
    return add(families, families.ana, families.anas)


@pytest.fixture
def job(families: Families, reading: UUID) -> UUID:
    """The one that the trigger asked for, claimed."""
    with families.worker() as worker:
        row = worker.execute(CLAIM).one()
    assert (row.workspace_id, row.attempt) == (families.anas, 1)
    job: UUID = row.id
    return job


def write(families: Families, job: UUID, reading: UUID, page: int = 0) -> None:
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job})
        worker.execute(WRITE, {"job": job, "reading": reading, "page": page, "passages": PASSAGES})


def test_the_worker_opens_the_pages_of_its_job(families: Families, job: UUID, reading: UUID) -> None:
    with families.worker(families.ana, families.anas) as worker:
        rows = worker.execute(OPEN, {"job": job, "attempt": 1}).all()
    assert [tuple(row) for row in rows] == [
        (reading, 0, [0, 1], ["Une tante.", "Un gateau."]),
        (reading, 1, [], []),
    ]


def test_it_opens_nothing_else(families: Families, job: UUID) -> None:
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    [child] = families.admin("SELECT id FROM learn.profiles")
    assert isinstance(child, UUID)
    for who, attempt in (
        ((), 1),
        ((ben, bens), 1),
        ((ben, anas), 1),
        ((ana, anas, child), 1),
        ((ana, anas), 2),
    ):
        with families.worker(*who) as worker:
            assert worker.execute(OPEN, {"job": job, "attempt": attempt}).all() == [], who
    families.admin("UPDATE ops.jobs SET kind = 'read_document'")
    with families.worker(ana, anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == [], "a job of another kind"
    families.admin("UPDATE ops.jobs SET kind = 'read_meaning'")
    with families.worker(ana, anas) as worker:
        worker.execute(FINISH, {"job": job})
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == [], "a finished job"


def test_it_writes_once_and_only_with_the_job_that_it_finishes(
    families: Families, job: UUID, reading: UUID
) -> None:
    asked = {"job": job, "reading": reading, "page": 0, "passages": PASSAGES}
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(WRITE, asked)
    assert families.admin("SELECT count(*) FROM search.passages") == [0], "not finished"
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job})
        for other in ({"reading": uuid4()}, {"page": 7}, {"job": uuid4()}):
            worker.execute(WRITE, {**asked, **other})
    assert families.admin("SELECT count(*) FROM search.passages") == [0], "another page, or another job"
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(WRITE, asked)
        worker.execute(WRITE, {**asked, "passages": "[]"})
        worker.execute(WRITE, asked)
    with families.worker(families.ben, families.bens) as worker:
        worker.execute(WRITE, {**asked, "page": 1})
    families.admin("UPDATE ops.jobs SET kind = 'read_document'")
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(WRITE, {**asked, "page": 1})
    assert families.admin("SELECT page FROM search.passages") == [0]
    assert families.admin("SELECT space FROM search.pages ORDER BY page") == ["s/1", None]


def test_it_acts_for_who_asked_and_not_for_the_other_adult(
    families: Families, job: UUID, reading: UUID
) -> None:
    add = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :ben, 'guardian')"
    families.admin(add, space=families.anas, ben=families.ben)
    with families.worker(families.ben, families.anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == []
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job})
    with families.worker(families.ben, families.anas) as worker:
        worker.execute(WRITE, {"job": job, "reading": reading, "page": 0, "passages": PASSAGES})
    assert families.admin("SELECT count(*) FROM search.passages") == [0]


def test_an_old_job_writes_nothing_over_a_correction(families: Families, job: UUID, reading: UUID) -> None:
    with families.api(families.ana, families.anas) as api:
        values = {"space": families.anas, "reading": reading, "line": 0, "text": "Une tarte."}
        api.execute(text(CORRECT), values)
    write(families, job, reading)
    assert families.admin("SELECT count(*) FROM search.passages") == [0]
    with families.worker() as worker:
        row = worker.execute(CLAIM).one()
    with families.worker(families.ana, families.anas) as worker:
        [page] = worker.execute(OPEN, {"job": row.id, "attempt": 1}).all()
    assert (page.page, page.texts) == (0, ["Une tarte.", "Un gateau."])


def test_only_an_adult_of_the_family_sees_the_passages(families: Families, job: UUID, reading: UUID) -> None:
    write(families, job, reading)
    [child] = families.admin("SELECT id FROM learn.profiles")
    assert isinstance(child, UUID)
    for who, seen in (
        ((families.ana, families.anas), [(0, 0, 0, 1)]),
        ((families.ana, families.anas, child), []),
        ((families.ben, families.anas), []),
        ((families.ben, families.bens), []),
        ((families.ana, families.bens), []),
        ((), []),
    ):
        with families.api(*who) as api:
            assert [tuple(row) for row in api.execute(SEEN).all()] == seen, who


def test_only_an_adult_of_the_family_asks_again(families: Families, reading: UUID) -> None:
    """And only for this child, and only when nothing is waiting."""
    versions = "SELECT DISTINCT version FROM search.pages"
    [child] = families.admin("SELECT id FROM learn.profiles")
    [before] = families.admin(versions)
    with families.api(families.ana, families.anas) as api:
        api.execute(ASK, {"profile": child})
    assert families.admin(versions) == [before], "a job is waiting"
    families.admin("UPDATE ops.jobs SET state = 'failed'")
    assert isinstance(child, UUID)
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    for who in ((), (ben, bens), (ben, anas), (ana, anas, child)):
        with families.api(*who) as api:
            api.execute(ASK, {"profile": child})
    with families.api(families.ana, families.anas) as api:
        api.execute(ASK, {"profile": uuid4()})
    assert families.admin(versions) == [before]
    with families.api(families.ana, families.anas) as api:
        api.execute(ASK, {"profile": child})
    [after] = families.admin(versions)
    assert after != before
    assert families.admin("SELECT target FROM ops.jobs WHERE state = 'queued'") == [after]


def test_two_questions_at_the_same_moment_ask_once(families: Families, reading: UUID) -> None:
    families.admin("UPDATE ops.jobs SET state = 'failed'")
    [child] = families.admin("SELECT id FROM learn.profiles")

    def ask() -> None:
        with families.api(families.ana, families.anas) as api:
            api.execute(ASK, {"profile": child})

    with ThreadPoolExecutor(1) as pool:
        with families.api(families.ana, families.anas) as api:
            api.execute(ASK, {"profile": child})
            second = pool.submit(ask)
            deadline = time.monotonic() + 10
            while not families.admin("SELECT 1 FROM pg_stat_activity WHERE wait_event_type = 'Lock'"):
                assert time.monotonic() < deadline, "nobody waited"
                time.sleep(0.02)
        second.result(timeout=20)
    assert families.admin("SELECT count(*) FROM ops.jobs WHERE state = 'queued'") == [1]


@pytest.mark.parametrize(
    "attack",
    [
        "INSERT INTO search.passages SELECT * FROM search.passages",
        "UPDATE search.passages SET number = 2",
        "DELETE FROM search.passages",
        "UPDATE search.pages SET space = 's/2'",
        "SELECT search.open_pages(uuidv7(), 1)",
        "SELECT search.write_meaning(uuidv7(), uuidv7(), 0, 's/1', '[]')",
    ],
)
def test_the_api_cannot_write_a_meaning(families: Families, attack: str) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(text(attack))


@pytest.mark.parametrize(
    "attack", ["SELECT page FROM search.passages", "SELECT search.ask_meaning(uuidv7(), 's/1')"]
)
def test_the_worker_has_nothing_more(families: Families, attack: str) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        families.worker(families.ana, families.anas) as worker,
    ):
        worker.execute(text(attack))


def test_a_page_that_was_there_before_waits_for_a_question(database: str) -> None:
    owner = connect("learniverse_owner", database)
    upgrade(owner, target="0023")
    families = Families(database)
    reading = add(families, families.ana, families.anas)
    upgrade(owner)
    assert families.admin("SELECT count(*) FROM ops.jobs") == [0]
    assert families.admin("SELECT space FROM search.pages") == [None, None]
    [child] = families.admin("SELECT id FROM learn.profiles")
    with families.api(families.ana, families.anas) as api:
        api.execute(ASK, {"profile": child})
    with families.worker() as worker:
        row = worker.execute(CLAIM).one()
    with families.worker(families.ana, families.anas) as worker:
        rows = worker.execute(OPEN, {"job": row.id, "attempt": 1}).all()
    assert [(one.reading_id, one.page) for one in rows] == [(reading, 0), (reading, 1)]
