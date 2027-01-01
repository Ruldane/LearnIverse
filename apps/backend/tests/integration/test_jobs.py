"""What the database guarantees about a job, whoever calls it."""

from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, Row, text
from sqlalchemy.exc import DBAPIError

from tests.integration.conftest import connect
from tests.integration.families import Families

ASK = text("SELECT ops.ask_job(:kind, :target)")
CLAIM = text("SELECT * FROM ops.claim_job(:kinds, :lease)")
HOLD = text("SELECT ops.hold_job(:id, :attempt, 60)")
FINISH = text("SELECT ops.finish_job(:id, :attempt)")
GIVE_UP = text("SELECT ops.give_up_job(:id, :attempt, 'unavailable', 0)")
STATE = "SELECT state || ' ' || attempts || ' ' || coalesce(failure, '') FROM ops.jobs ORDER BY id"


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


@pytest.fixture
def children(families: Families) -> tuple[UUID, UUID]:
    add = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id"
    leo, mia = (UUID(str(families.admin(add, space=families.anas, alias=a)[0])) for a in ("Leo", "Mia"))
    return leo, mia


def ask(families: Families, *who: UUID, target: UUID | None = None, kind: str = "note") -> UUID | None:
    with families.api(*who) as api:
        job: UUID | None = api.execute(ASK, {"kind": kind, "target": target or uuid4()}).scalar_one()
        return job


def claim(
    connection: Connection, lease: float = 60, kinds: tuple[str, ...] = ("note",)
) -> Row[tuple[object]]:
    return connection.execute(CLAIM, {"kinds": list(kinds), "lease": lease}).one()


def claimed(families: Families, lease: float = 60, kinds: tuple[str, ...] = ("note",)) -> int | None:
    """The number of the attempt."""
    with families.worker() as worker:
        row = worker.execute(CLAIM, {"kinds": list(kinds), "lease": lease}).one_or_none()
        return row.attempt if row else None


def test_asking_twice_gives_the_same_job_and_two_children_never_share_one(
    families: Families, children: tuple[UUID, UUID]
) -> None:
    (leo, mia), target = children, uuid4()
    adult, home = families.ana, families.anas
    asked = [ask(families, adult, home, *child, target=target) for child in ((), (leo,), (mia,))]
    assert None not in asked
    assert len(set(asked)) == 3
    assert [ask(families, adult, home, *child, target=target) for child in ((), (leo,), (mia,))] == asked
    assert len(families.admin(STATE)) == 3
    assert ask(families, adult, home, target=target, kind="other") not in asked


def test_nobody_asks_without_access(families: Families, children: tuple[UUID, UUID]) -> None:
    ana, ben, anas = families.ana, families.ben, families.anas
    for nobody in ((), (ana,), (ben, anas), (ben, anas, children[0])):
        assert ask(families, *nobody) is None
    with pytest.raises(DBAPIError, match="foreign key"):
        ask(families, ben, families.bens, children[0])
    assert families.admin(STATE) == []


def test_two_workers_take_two_jobs_at_the_same_time(families: Families) -> None:
    first, second = (ask(families, families.ana, families.anas) for _ in range(2))
    with families.worker() as one, families.worker() as other:
        assert (claim(one).id, claim(other).id) == (first, second)
        with families.worker() as third:
            assert third.execute(CLAIM, {"kinds": ["note"], "lease": 60}).all() == []
    assert claimed(families) is None


def test_a_claim_says_for_whom_to_work(families: Families, children: tuple[UUID, UUID]) -> None:
    target = uuid4()
    job = ask(families, families.ana, families.anas, children[0], target=target)
    with families.worker() as worker:
        row = claim(worker)
    assert (row.id, row.user_id, row.workspace_id, row.profile_id, row.kind, row.target, row.attempt) == (
        job, families.ana, families.anas, children[0], "note", target, 1,
    )  # fmt: skip


def test_an_old_attempt_can_do_nothing_more(families: Families) -> None:
    job = ask(families, families.ana, families.anas)
    assert claimed(families, lease=0) == 1
    assert claimed(families) == 2
    old, new = ({"id": job, "attempt": attempt} for attempt in (1, 2))
    with families.worker(families.ana, families.anas) as worker:
        assert [worker.execute(call, old).scalar_one() for call in (HOLD, FINISH)] == [False, False]
        worker.execute(GIVE_UP, old)
    assert families.admin(STATE) == ["running 2 "]
    with families.worker(families.ana, families.anas) as worker:
        assert [worker.execute(call, new).scalar_one() for call in (HOLD, FINISH)] == [True, True]
        # Finished is finished, for the winner too.
        assert [worker.execute(call, new).scalar_one() for call in (HOLD, FINISH)] == [False, False]
        worker.execute(GIVE_UP, new)
    assert families.admin(STATE) == ["completed 2 "]
    assert claimed(families) is None


def test_only_the_person_who_asked_can_finish(families: Families, children: tuple[UUID, UUID]) -> None:
    leo, mia = children
    job = ask(families, families.ana, families.anas, leo)
    claimed(families)
    ana, ben, anas = families.ana, families.ben, families.anas
    for somebody in ((), (ana, anas), (ana, anas, mia), (ben, anas, leo), (ben, families.bens)):
        with families.worker(*somebody) as worker:
            for call in (HOLD, FINISH):
                assert worker.execute(call, {"id": job, "attempt": 1}).scalar_one() is False
    families.admin("UPDATE iam.memberships SET revoked_at = now() WHERE user_id = :ana", ana=ana)
    with families.worker(ana, anas, leo) as worker:
        for call in (HOLD, FINISH):
            assert worker.execute(call, {"id": job, "attempt": 1}).scalar_one() is False


def test_two_adults_of_one_family_have_their_own_jobs(families: Families) -> None:
    join = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :person, 'guardian')"
    families.admin(join, space=families.anas, person=families.ben)
    target = uuid4()
    job = ask(families, families.ana, families.anas, target=target)
    claimed(families)
    with families.worker(families.ben, families.anas) as worker:
        for call in (HOLD, FINISH):
            assert worker.execute(call, {"id": job, "attempt": 1}).scalar_one() is False
    assert ask(families, families.ben, families.anas, target=target) not in (job, None)


def test_the_last_attempt_is_left_in_peace(families: Families) -> None:
    ask(families, families.ana, families.anas)
    assert [claimed(families, lease=0), claimed(families, lease=0), claimed(families)] == [1, 2, 3]
    assert claimed(families) is None
    assert families.admin(STATE) == ["running 3 "]


def test_a_job_that_stops_its_worker_ends_after_three_attempts(families: Families) -> None:
    ask(families, families.ana, families.anas)
    assert [claimed(families, lease=0) for _ in range(4)] == [1, 2, 3, None]
    assert families.admin(STATE) == ["failed 3 worker_lost"]


def test_a_worker_takes_only_what_it_knows(families: Families) -> None:
    ask(families, families.ana, families.anas, kind="future")
    assert claimed(families) is None
    assert claimed(families, kinds=("note", "future")) == 1


def test_it_goes_with_the_child_the_account_and_the_space(
    families: Families, children: tuple[UUID, UUID]
) -> None:
    leo, _ = children
    for who in (
        (families.ana, families.anas, leo),
        (families.ana, families.anas),
        (families.ben, families.bens),
    ):
        ask(families, *who)
    for delete, left in (
        (f"DELETE FROM learn.profiles WHERE id = '{leo}'", 2),
        (f"DELETE FROM iam.workspaces WHERE id = '{families.anas}'", 1),
        (f"DELETE FROM iam.users WHERE id = '{families.ben}'", 0),
    ):
        families.admin(delete)
        assert len(families.admin(STATE)) == left


@pytest.mark.parametrize(
    "attack",
    [
        "SELECT count(*) FROM ops.jobs",
        "UPDATE ops.jobs SET state = 'completed'",
        "DELETE FROM ops.jobs",
        "INSERT INTO ops.jobs (workspace_id, kind) VALUES (uuidv7(), 'note')",
    ],
)
def test_the_application_has_no_right_on_the_table(families: Families, attack: str) -> None:
    ask(families, families.ana, families.anas)
    refused = pytest.raises(DBAPIError, match="permission denied for table jobs")
    with refused, families.api(families.ana, families.anas) as api:
        api.execute(text(attack))


@pytest.mark.parametrize(
    "attack",
    [
        "ops.claim_job(ARRAY['note'], 60)",
        "ops.hold_job(uuidv7(), 1, 60)",
        "ops.finish_job(uuidv7(), 1)",
        "ops.give_up_job(uuidv7(), 1, 'x', NULL)",
    ],
)
def test_the_application_asks_and_never_works(families: Families, attack: str) -> None:
    refused = pytest.raises(DBAPIError, match="permission denied for function")
    with refused, families.api(families.ana, families.anas) as api:
        api.execute(text(f"SELECT {attack}"))


def test_a_function_with_a_mistake_is_still_stopped(families: Families) -> None:
    """The functions run as the owner of the table, and its rules bind the owner too."""
    ask(families, families.ana, families.anas)
    owner = connect("learniverse_owner", families.database)
    complete = text("UPDATE ops.jobs SET state = 'completed'")
    ask_for_ana = text("""
        INSERT INTO ops.jobs (workspace_id, user_id, kind, target) VALUES (:space, :person, 'note', uuidv7())
    """)
    for attack in (complete, ask_for_ana):
        with pytest.raises(DBAPIError, match="row-level security"), owner.begin() as connection:
            connection.execute(attack, {"space": families.anas, "person": families.ana})
    families.admin("UPDATE ops.jobs SET state = 'completed'")
    with owner.begin() as connection:
        assert connection.execute(text("UPDATE ops.jobs SET state = 'queued'")).rowcount == 0


@pytest.mark.parametrize("words", ["Leo is slow", "", "UPPER"])
def test_no_text_about_a_child_can_enter(families: Families, words: str) -> None:
    with pytest.raises(DBAPIError, match="jobs_kind_check"):
        ask(families, families.ana, families.anas, kind=words)
    job = ask(families, families.ana, families.anas)
    claimed(families)
    with pytest.raises(DBAPIError, match="jobs_failure_check"), families.worker() as worker:
        give_up = text("SELECT ops.give_up_job(:id, 1, :words, NULL)")
        worker.execute(give_up, {"id": job, "words": words})


def test_the_queue_is_read_through_an_index(families: Families) -> None:
    """Finished jobs stay, so their number must not slow the next claim."""
    families.admin("""
        INSERT INTO ops.jobs (workspace_id, user_id, kind, target, state, attempts)
        SELECT m.workspace_id, m.user_id, 'note', uuidv7(), 'completed', 1
        FROM iam.memberships m, generate_series(1, 5000)
    """)
    families.admin("ANALYZE ops.jobs")
    ask(families, families.ana, families.anas)
    with connect("postgres", families.database).begin() as admin:
        plan = admin.execute(
            text("""
                EXPLAIN SELECT id FROM ops.jobs WHERE state IN ('queued', 'running') AND due_at <= now()
                ORDER BY due_at, id LIMIT 1
            """)
        ).scalars()
        assert "jobs_waiting" in "\n".join(plan)
