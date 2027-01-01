"""What is written about a call to a model, and the ceilings, on the real database."""

import asyncio
import subprocess
import sys
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.migrations import upgrade
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.ai.gateway.budgets import Accounts, most_read
from learniverse.ai.gateway.contracts import Answer, Order, Unknown
from learniverse.ai.gateway.prices import most_cost
from learniverse.kernel.access import Actor
from learniverse.modules.operations.adapters.calls import PostgresCalls
from learniverse.modules.operations.adapters.jobs import Effect, PostgresJobs
from learniverse.modules.operations.public import (
    Job,
    JobRefused,
    ModelCall,
    ModelResult,
    SpendingLimits,
    Worker,
)
from tests.fakes.provider import order
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.job_worker import writes
from tests.integration.test_jobs import STATE, ask

# In millionths of a dollar, like every amount here.
LIMITS = SpendingLimits(family=1000, everybody=1500)
GOOD = ModelResult("ok", "fake", "fake/1", 70, 30, '{"lesson":"Bravo"}')
OPEN = text("""
    SELECT * FROM ops.open_call(:job, 1, 'plan', repeat('a', 64), 'probe', 'probe/1.0.0', 9, 1000, 1000, 1500)
""")
SPENT = "SELECT outcome || ' ' || cost FROM ops.model_calls ORDER BY id"
ANSWERS = "SELECT coalesce(answer, '') FROM ops.model_steps ORDER BY job_id, step"
REVOKE = "UPDATE iam.memberships SET revoked_at = now()"
CLAIM = text("SELECT * FROM ops.claim_job(ARRAY['note'], 60)")


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


@pytest.fixture
def job(families: Families) -> Job:
    return held(families, families.ana, families.anas)


def held(families: Families, *who: UUID) -> Job:
    """A job that somebody asked for, and that a worker just took."""
    asked = ask(families, *who)
    assert asked
    return taken(families, asked)


def taken(families: Families, job: UUID) -> Job:
    """Even when another worker has it: its lease is over."""
    families.admin("UPDATE ops.jobs SET due_at = now() WHERE id = :job", job=job)
    with families.worker() as worker:
        row = worker.execute(CLAIM).one()
    return Job(
        row.id, Actor(row.user_id, row.workspace_id, row.profile_id), row.kind, row.target, row.attempt
    )


def call(step: str = "plan", digest: str = "a" * 64, most: int = 400) -> ModelCall:
    return ModelCall(step, digest, "probe", "probe/1.0.0", 9, most)


def using[Told](
    families: Families, use: Callable[[PostgresCalls], Awaitable[Told]], limits: SpendingLimits = LIMITS
) -> Told:
    async def told() -> Told:
        engine = async_engine(url("learniverse_worker", families.database))
        try:
            return await use(PostgresCalls(Transactions(engine), limits))
        finally:
            await engine.dispose()

    return asyncio.run(told())


def opened(
    families: Families, job: Job, asked: ModelCall | None = None, limits: SpendingLimits = LIMITS
) -> UUID | ModelResult:
    return using(families, lambda calls: calls.open(job, asked or call()), limits)


def sent(families: Families, job: Job, asked: ModelCall | None = None) -> UUID:
    number = opened(families, job, asked)
    assert isinstance(number, UUID)
    return number


def closed(
    families: Families, job: Job, number: UUID, result: ModelResult = GOOD, cost: int | None = 100
) -> None:
    using(families, lambda calls: calls.close(job, number, result, cost))


def refused(families: Families, job: Job, asked: ModelCall | None = None) -> str:
    with pytest.raises(JobRefused) as refusal:
        opened(families, job, asked)
    return refusal.value.code


def finish(families: Families, job: Job, attempt: int | None = None) -> None:
    who = job.actor
    with families.worker(who.user_id, who.workspace_id, who.profile_id) as worker:
        done = text("SELECT ops.finish_job(:id, :attempt)")
        assert worker.execute(done, {"id": job.id, "attempt": attempt or job.attempt}).scalar_one()


def test_a_call_is_born_unknown_and_counts_at_its_most(families: Families, job: Job) -> None:
    number = sent(families, job)
    assert families.admin(SPENT) == ["unknown 400"]
    closed(families, job, number)
    assert families.admin(SPENT) == ["ok 100"]
    [line] = families.admin("SELECT to_jsonb(c) FROM ops.model_calls AS c")
    assert isinstance(line, dict)
    assert line["workspace_id"] == str(families.anas)
    assert (line["purpose"], line["prompt"], line["provider"], line["model"]) == (
        "probe", "probe/1.0.0", "fake", "fake/1",
    )  # fmt: skip


def test_the_next_attempt_finds_what_the_first_one_got(families: Families, job: Job) -> None:
    closed(families, job, sent(families, job))
    again = taken(families, job.id)
    assert again.attempt == 2
    assert opened(families, again) == GOOD
    assert families.admin(SPENT) == ["ok 100"]


def test_the_next_attempt_never_sends_what_may_have_been_received(families: Families, job: Job) -> None:
    sent(families, job)
    assert opened(families, taken(families, job.id)) == ModelResult("unknown", "none", "none")
    assert families.admin(SPENT) == ["unknown 400"]


def test_what_was_certainly_not_done_can_be_sent_again(families: Families, job: Job) -> None:
    closed(families, job, sent(families, job), ModelResult("unavailable", "none", "none"), None)
    assert families.admin(SPENT) == ["unavailable 0"]
    number = sent(families, taken(families, job.id), call(digest="b" * 64))
    assert families.admin(SPENT) == ["unavailable 0", "unknown 400"]
    closed(families, job, number)
    assert families.admin(SPENT) == ["unavailable 0", "ok 100"]
    assert opened(families, taken(families, job.id), call(digest="b" * 64)) == GOOD


def test_a_step_has_one_order_and_another_step_has_its_own(families: Families, job: Job) -> None:
    sent(families, job)
    assert refused(families, job, call(digest="b" * 64)) == "order_changed"
    assert sent(families, job, call("plan_repair"))
    assert families.admin(SPENT) == ["unknown 400", "unknown 400"]


def test_a_late_answer_corrects_the_count(families: Families, job: Job) -> None:
    """The worker was paused, another one took its job: what was paid is still known."""
    number = sent(families, job)
    taken(families, job.id)
    closed(families, job, number)
    assert families.admin(SPENT) == ["ok 100"]


def test_an_answer_is_written_once(families: Families, job: Job) -> None:
    number = sent(families, job)
    closed(families, job, number)
    closed(families, job, number, ModelResult("unavailable", "none", "none"), None)
    assert families.admin(SPENT) == ["ok 100"]


def test_a_family_that_reaches_its_ceiling_stops_nobody_else(families: Families, job: Job) -> None:
    sent(families, job, call("one", most=600))
    assert refused(families, job, call("two", most=401)) == "family_budget_spent"
    assert families.admin("SELECT step FROM ops.model_steps") == ["one"]
    sent(families, job, call("two", most=400))
    other = held(families, families.ben, families.bens)
    assert refused(families, other, call(most=501)) == "budget_spent"
    sent(families, other, call(most=500))
    assert families.admin(SPENT) == ["unknown 600", "unknown 400", "unknown 500"]


def test_what_is_known_gives_the_rest_back(families: Families, job: Job) -> None:
    number = sent(families, job, call("one", most=1000))
    assert refused(families, job, call("two", most=1)) == "family_budget_spent"
    closed(families, job, number)
    sent(families, job, call("two", most=900))


def test_what_was_spent_yesterday_does_not_count_and_is_erased_later(families: Families, job: Job) -> None:
    sent(families, job, call("one", most=1000))
    families.admin("UPDATE ops.model_calls SET created_at = now() - interval '23 hours'")
    assert refused(families, job, call("two", most=1)) == "family_budget_spent"
    families.admin("UPDATE ops.model_calls SET created_at = now() - interval '25 hours'")
    sent(families, job, call("two", most=1000))
    families.admin("UPDATE ops.model_calls SET created_at = now() - interval '91 days'")
    sent(families, job, call("three", most=1000))
    assert families.admin(SPENT) == ["unknown 1000"]


def test_an_answer_without_a_price_counts_at_the_most(families: Families, job: Job) -> None:
    closed(families, job, sent(families, job), cost=None)
    assert families.admin(SPENT) == ["ok 400"]
    assert opened(families, taken(families, job.id)) == GOOD, "the answer is not lost"


def test_the_tokens_stay_written_next_to_the_cost(families: Families, job: Job) -> None:
    number = sent(families, job)
    assert families.admin("SELECT tokens || ' ' || cost FROM ops.model_calls") == ["9 400"]
    closed(families, job, number, cost=0)
    assert families.admin("SELECT tokens || ' ' || cost FROM ops.model_calls") == ["100 0"]


def test_a_day_can_cost_more_than_a_small_number_holds(families: Families, job: Job) -> None:
    dear = 3_000_000_000
    large = SpendingLimits(2 * dear, 2 * dear)
    assert opened(families, job, call("one", most=dear), large)
    assert opened(families, job, call("two", most=dear), large)
    with pytest.raises(JobRefused, match="family_budget_spent"):
        opened(families, job, call("three", most=1), large)


def test_lines_written_before_the_prices_count_at_the_most(database: str) -> None:
    owner, admin = connect("learniverse_owner", database), connect("postgres", database)
    upgrade(owner, target="0025")
    with admin.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO ops.model_calls
                    (purpose, prompt, most_tokens, outcome, input_tokens, output_tokens)
                VALUES ('probe', 'probe/1.0.0', 1000, 'ok', 5, 5),
                       ('probe', 'probe/1.0.0', 7, 'unknown', NULL, NULL),
                       ('probe', 'probe/1.0.0', 9, 'unavailable', NULL, NULL)
            """)
        )
    upgrade(owner)
    with admin.connect() as connection:
        costs = connection.execute(text("SELECT cost FROM ops.model_calls ORDER BY id")).scalars().all()
        forced = text("SELECT relforcerowsecurity FROM pg_class WHERE oid = 'ops.model_calls'::regclass")
        assert (costs, connection.execute(forced).scalar_one()) == ([20_000, 140, 0], True)


def test_two_orders_for_the_last_cents(families: Families, job: Job) -> None:
    """The second one waits until the first one is counted, then is refused."""
    other = held(families, families.ana, families.anas)
    with families.worker(families.ana, families.anas) as first:
        assert first.execute(OPEN, {"job": job.id}).one().verdict == "sent"
        with (
            pytest.raises(DBAPIError, match="lock timeout"),
            families.worker(families.ana, families.anas) as second,
        ):
            second.execute(text("SET LOCAL lock_timeout = '300ms'"))
            second.execute(OPEN, {"job": other.id})
    assert refused(families, other, call(most=1)) == "family_budget_spent"
    assert families.admin(SPENT) == ["unknown 1000"]


def test_the_answer_ends_with_its_job_and_the_count_does_not(families: Families, job: Job) -> None:
    closed(families, job, sent(families, job))
    other = held(families, families.ana, families.anas)
    sent(families, other)
    assert families.admin(ANSWERS) == [GOOD.answer, ""]
    finish(families, job)
    assert families.admin(ANSWERS) == [""], "the one of the other job stays"
    finish(families, other)
    assert families.admin(ANSWERS) == []
    assert families.admin(SPENT) == ["ok 100", "unknown 400"]


def test_the_answer_ends_with_a_job_that_fails_and_stays_while_it_waits(families: Families, job: Job) -> None:
    closed(families, job, sent(families, job))
    give_up = text("SELECT ops.give_up_job(:id, :attempt, 'unavailable', :retry)")
    with families.worker() as worker:
        worker.execute(give_up, {"id": job.id, "attempt": 1, "retry": 0})
    assert families.admin(ANSWERS) == [GOOD.answer]
    assert refused(families, job, call("more")) == "access_ended", "nobody holds a job that waits"
    again = taken(families, job.id)
    with families.worker() as worker:
        worker.execute(give_up, {"id": again.id, "attempt": 2, "retry": None})
    assert (families.admin(STATE), families.admin(ANSWERS)) == (["failed 2 unavailable"], [])


def test_erasing_a_family_erases_the_answer_and_not_what_was_spent(families: Families, job: Job) -> None:
    closed(families, job, sent(families, job, call(most=1000)))
    other = held(families, families.ben, families.bens)
    sent(families, other, call(most=1000))
    families.admin("DELETE FROM iam.workspaces WHERE id = :space", space=families.anas)
    assert families.admin(ANSWERS) == [""]
    assert families.admin("SELECT count(*) FROM ops.model_calls WHERE workspace_id IS NULL") == [1]
    families.admin("DELETE FROM iam.workspaces WHERE id = :space", space=families.bens)
    assert families.admin(SPENT) == ["ok 100", "unknown 1000"]


def test_only_who_holds_the_job_with_access_opens_a_call(families: Families, job: Job) -> None:
    ben = Actor(families.ben, families.bens, None)
    for wrong in (
        Job(job.id, job.actor, job.kind, job.target, 2),
        Job(job.id, ben, job.kind, job.target, 1),
        Job(uuid4(), job.actor, job.kind, job.target, 1),
    ):
        assert refused(families, wrong) == "access_ended"
    families.admin(REVOKE)
    assert refused(families, job) == "access_ended"
    assert families.admin(SPENT) == []


def test_a_finished_job_opens_nothing(families: Families, job: Job) -> None:
    finish(families, job)
    assert refused(families, job) == "access_ended"


def test_access_that_ends_during_the_call_keeps_the_count_and_not_the_answer(
    families: Families, job: Job
) -> None:
    number = sent(families, job)
    families.admin(REVOKE)
    closed(families, job, number)
    assert (families.admin(SPENT), families.admin(ANSWERS)) == (["ok 100"], [""])


@pytest.mark.parametrize("role", ["api", "worker"])
@pytest.mark.parametrize("table", ["ops.model_calls", "ops.model_steps"])
def test_nobody_reads_the_tables(families: Families, job: Job, role: str, table: str) -> None:
    reach = families.api if role == "api" else families.worker
    with pytest.raises(DBAPIError, match="permission denied"), reach(families.ana, families.anas) as one:
        one.execute(text(f"SELECT * FROM {table}"))


@pytest.mark.parametrize(
    "wrong",
    [
        call("Léo"),
        call(digest="Léo"),
        call(most=-1),
        ModelCall("plan", "a" * 64, "probe", "p/1.0.0", 0, 1),
        ModelCall("plan", "a" * 64, "Un mot", "p/1.0.0", 1, 1),
        ModelCall("plan", "a" * 64, "probe", "Un mot", 1, 1),
    ],
)
def test_no_free_text_enters(families: Families, job: Job, wrong: ModelCall) -> None:
    with pytest.raises(DBAPIError, match="check constraint"):
        opened(families, job, wrong)
    assert families.admin(SPENT) == []


def test_a_killed_worker_leaves_unknown_behind_and_nothing_is_sent_again(families: Families) -> None:
    assert ask(families, families.ana, families.anas)
    command = [sys.executable, "-m", "tests.integration.paying_worker", families.database]
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as worker:
        assert worker.stdout and worker.stdout.readline() == "sent\n"
        worker.kill()
    most = most_cost(most_read(order()), order().most_output_tokens)
    assert families.admin(SPENT) == [f"unknown {most}"]

    async def replaced() -> None:
        begin = Transactions(engine := async_engine(url("learniverse_worker", families.database)))
        accounts = Accounts(Never(), PostgresCalls(begin, SpendingLimits(10**9, 10**9)))

        async def work(job: Job) -> Effect:
            answer = await accounts.step(job, "plan").ask(order())
            assert answer.outcome == Unknown()
            return writes("told")

        async with asyncio.timeout(15):
            while not await Worker(PostgresJobs(begin), {"note": work}).once():
                await asyncio.sleep(0.05)
        await engine.dispose()

    asyncio.run(replaced())
    assert families.admin(STATE) == ["completed 2 "]
    assert families.admin(SPENT) == [f"unknown {most}"]


class Never:
    async def ask(self, order: Order) -> Answer:
        raise AssertionError("sent again")
