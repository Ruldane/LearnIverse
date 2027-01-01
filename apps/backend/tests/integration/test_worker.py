"""The loop of a worker on the real database, and real processes that are stopped in the middle."""

import asyncio
import signal
import subprocess
import sys
from collections.abc import Awaitable, Callable, Iterator
from contextlib import AbstractAsyncContextManager, contextmanager
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.modules.operations.adapters.jobs import Effect, PostgresJobs
from learniverse.modules.operations.public import Job, JobRefused, Worker
from tests.integration.conftest import url
from tests.integration.families import Families
from tests.integration.job_worker import writes
from tests.integration.test_jobs import STATE, ask

type Work = Callable[[Job], Awaitable[Effect]]
REVOKE = "UPDATE iam.memberships SET revoked_at = now()"
NOW = "UPDATE ops.jobs SET due_at = now()"


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


@pytest.fixture
def job(families: Families) -> UUID:
    asked = ask(families, families.ana, families.anas)
    assert asked
    return asked


def with_worker[Told](
    families: Families, work: Work, use: Callable[[Worker[Effect]], Awaitable[Told]], lease: float = 60
) -> Told:
    async def told() -> Told:
        engine = async_engine(url("learniverse_worker", families.database))
        try:
            queue = PostgresJobs(Transactions(engine))
            return await use(Worker(queue, {"note": work}, lease=lease, idle=0.05))
        finally:
            await engine.dispose()

    return asyncio.run(told())


def once(families: Families, work: Work, lease: float = 60) -> bool:
    return with_worker(families, work, lambda worker: worker.once(), lease)


def effects(families: Families) -> list[object]:
    return families.admin("SELECT body FROM notes WHERE body <> 'private'")


async def simple(_: Job) -> Effect:
    return writes("done")


@contextmanager
def process(families: Families, lease: float) -> Iterator[subprocess.Popen[str]]:
    command = [sys.executable, "-m", "tests.integration.job_worker", families.database, str(lease)]
    pipe = subprocess.PIPE
    with subprocess.Popen(command, stdin=pipe, stdout=pipe, text=True) as running:
        assert running.stdout and running.stdout.readline() == "started\n"
        try:
            yield running
        finally:
            running.kill()


def wait_for_the_end_of_the_lease(families: Families, work: Work) -> None:
    async def soon(worker: Worker[Effect]) -> None:
        async with asyncio.timeout(15):
            while not await worker.once():
                await asyncio.sleep(0.05)

    with_worker(families, work, soon)


def test_a_killed_worker_is_replaced_and_the_effect_exists_once(families: Families, job: UUID) -> None:
    with process(families, lease=1.5) as worker:
        assert not once(families, simple)
        worker.kill()
        worker.wait()
        assert families.admin(STATE) == ["running 1 "]
        wait_for_the_end_of_the_lease(families, simple)
    assert (effects(families), families.admin(STATE)) == (["done"], ["completed 2 "])
    assert not once(families, simple)


def test_a_paused_worker_that_wakes_up_writes_nothing(families: Families, job: UUID) -> None:
    with process(families, lease=1.5) as worker:
        worker.send_signal(signal.SIGSTOP)
        wait_for_the_end_of_the_lease(families, simple)
        worker.send_signal(signal.SIGCONT)
        out, _ = worker.communicate("go\n", timeout=15)
        assert out == "ended\n"
    assert (effects(families), families.admin(STATE)) == (["done"], ["completed 2 "])


def test_a_long_work_keeps_its_job(families: Families, job: UUID) -> None:
    with process(families, lease=0.6) as worker:

        async def look(other: Worker[Effect]) -> list[bool]:
            found = []
            for _ in range(15):
                await asyncio.sleep(0.1)
                found.append(await other.once())
            return found

        assert not any(with_worker(families, simple, look))
        worker.communicate("go\n", timeout=15)
    assert (effects(families), families.admin(STATE)) == (["from the process"], ["completed 1 "])


def test_without_its_effect_a_job_is_not_completed(families: Families, job: UUID) -> None:
    async def half(_: Job) -> Effect:
        async def effect(connection: AsyncConnection) -> None:
            await writes("half")(connection)
            raise ZeroDivisionError

        return effect

    assert once(families, half)
    assert (effects(families), families.admin(STATE)) == ([], ["failed 1 broken"])


def test_after_a_removal_nothing_starts(families: Families, job: UUID) -> None:
    started = []

    async def work(job: Job) -> Effect:
        started.append(job)
        return writes("done")

    families.admin(REVOKE)
    assert once(families, work)
    assert (started, effects(families)) == ([], [])
    assert families.admin(STATE) == ["failed 1 access_ended"]


def test_after_a_removal_during_the_work_nothing_is_written(families: Families, job: UUID) -> None:
    async def work(_: Job) -> Effect:
        families.admin(REVOKE)
        return writes("done")

    assert once(families, work)
    assert (effects(families), families.admin(STATE)) == ([], ["failed 1 access_ended"])


def test_a_removal_stops_a_long_work(families: Families, job: UUID) -> None:
    ended = []

    async def work(_: Job) -> Effect:
        families.admin(REVOKE)
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            ended.append("stopped")
            raise
        return writes("done")

    assert once(families, work, lease=0.3)
    assert (ended, effects(families)) == (["stopped"], [])
    assert families.admin(STATE) == ["failed 1 access_ended"]


def test_what_does_not_answer_is_tried_again_three_times(families: Families, job: UUID) -> None:
    async def down(_: Job) -> Effect:
        raise Unavailable("elsewhere")

    for attempt in (1, 2):
        assert once(families, down)
        assert families.admin(STATE) == [f"queued {attempt} unavailable"]
        assert not once(families, down), "too early"
        families.admin(NOW)
    assert once(families, down)
    assert families.admin(STATE) == ["failed 3 unavailable"]
    families.admin(NOW)
    assert not once(families, simple)


def test_a_second_attempt_can_succeed(families: Families, job: UUID) -> None:
    async def down(_: Job) -> Effect:
        raise Unavailable("elsewhere")

    once(families, down)
    families.admin(NOW)
    assert once(families, simple)
    assert (effects(families), families.admin(STATE)) == (["done"], ["completed 2 "])


@pytest.mark.parametrize(
    ("error", "code"), [(JobRefused("too_large"), "too_large"), (KeyError("Leo"), "broken")]
)
def test_a_refusal_and_a_defect_are_not_tried_again(
    families: Families, job: UUID, error: Exception, code: str, caplog: pytest.LogCaptureFixture
) -> None:
    async def work(_: Job) -> Effect:
        raise error

    assert once(families, work)
    assert families.admin(STATE) == [f"failed 1 {code}"]
    families.admin(NOW)
    assert not once(families, simple)
    assert code in caplog.text
    assert "Leo" not in caplog.text


def test_a_sentence_given_as_a_code_is_a_defect(families: Families, job: UUID) -> None:
    async def work(_: Job) -> Effect:
        raise JobRefused("Leo is slow")

    assert once(families, work)
    assert families.admin(STATE) == ["failed 1 broken"]


def test_a_worker_goes_on_until_it_is_told_to_stop_then_ends_its_work(families: Families, job: UUID) -> None:
    ask(families, families.ben, families.bens)
    ask(families, families.ana, families.anas)

    async def use(worker: Worker[Effect]) -> None:
        async with asyncio.timeout(15):
            await worker.run(stop)

    stop = asyncio.Event()
    seen: list[Job] = []

    async def work(job: Job) -> Effect:
        seen.append(job)
        if len(seen) == 2:
            stop.set()
        return writes("done")

    with_worker(families, work, use)
    assert [job.actor.user_id for job in seen] == [families.ana, families.ben]
    assert sorted(map(str, families.admin(STATE))) == ["completed 1 ", "completed 1 ", "queued 0 "]
    spaces = text("SELECT count(DISTINCT workspace_id) FROM notes WHERE body = 'done'")
    assert families.admin(spaces.text) == [2]


def test_a_stopped_database_does_not_end_the_worker(families: Families, job: UUID) -> None:
    stop = asyncio.Event()

    async def work(_: Job) -> Effect:
        stop.set()
        return writes("done")

    async def told() -> None:
        # The first claim fails, as during a restart.
        engine = async_engine(url("learniverse_worker", families.database))
        wrong = async_engine(url("learniverse_worker", "nowhere"))
        engines = iter([wrong])

        def begin(actor: Actor | None = None, /) -> AbstractAsyncContextManager[AsyncConnection]:
            return Transactions(next(engines, engine))(actor)

        try:
            async with asyncio.timeout(15):
                await Worker(PostgresJobs(begin), {"note": work}, idle=0.05).run(stop)
        finally:
            await engine.dispose()
            await wrong.dispose()

    asyncio.run(told())
    assert effects(families) == ["done"]
