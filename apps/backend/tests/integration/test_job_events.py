"""The history of a job: complete, in order, for the person who asked, over a real connection that is cut."""

import asyncio
import json
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID, uuid4

import httpx2
import pytest
import uvicorn
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.oidc.settings import OidcSettings
from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.entrypoints.api import Voices, build
from learniverse.kernel.access import Actor
from learniverse.modules.operations.adapters.job_events import PostgresJobEvents
from learniverse.modules.operations.public import JobEvent, JobNews
from tests.fakes.encoder import FakeEncoder
from tests.fakes.engine import FakeEngine
from tests.fakes.listener import FakeListener
from tests.fakes.oidc import CLIENT_ID, CLIENT_SECRET, INTERNAL, ISSUER, PUBLIC, FakeProvider
from tests.fakes.renderer import FakeRenderer
from tests.fakes.speaker import FakeSpeaker
from tests.fakes.visitor import LOGOUT, ME, sign_in
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_jobs import FINISH, HOLD, ask, claimed
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

GIVE_UP = text("SELECT ops.give_up_job(:id, :attempt, :failure, :retry_in)")
STORY = """
    SELECT number || ' ' || state || ' ' || attempt || ' ' || coalesce(failure, '')
    FROM ops.job_events ORDER BY job_id, number
"""


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


@pytest.fixture
def job(families: Families) -> UUID:
    asked = ask(families, families.ana, families.anas)
    assert asked
    return asked


def give_up(families: Families, job: UUID, attempt: int, retry_in: float | None = 0) -> None:
    with families.worker() as worker:
        told = {"id": job, "attempt": attempt, "failure": "unavailable", "retry_in": retry_in}
        worker.execute(GIVE_UP, told)


def finish(families: Families, job: UUID, attempt: int, *who: UUID) -> bool:
    with families.worker(*(who or (families.ana, families.anas))) as worker:
        return bool(worker.execute(FINISH, {"id": job, "attempt": attempt}).scalar_one())


def since(database: str, actor: Actor, job: UUID, number: int = 0) -> JobNews | None:
    async def told() -> JobNews | None:
        engine = async_engine(url("learniverse_app", database))
        try:
            return await PostgresJobEvents(Transactions(engine)).since(actor, job, number)
        finally:
            await engine.dispose()

    return asyncio.run(told())


def seen(events: tuple[JobEvent, ...]) -> list[tuple[int, str, int, str | None]]:
    return [(event.number, event.state, event.attempt, event.failure) for event in events]


def test_each_change_leaves_one_event_in_order(families: Families, job: UUID) -> None:
    other = ask(families, families.ben, families.bens, kind="other")
    assert claimed(families) == 1
    with families.worker(families.ana, families.anas) as worker:
        assert worker.execute(HOLD, {"id": job, "attempt": 1}).scalar_one()
    give_up(families, job, 1)
    assert claimed(families) == 2
    assert finish(families, job, 2)
    assert other and ask(families, families.ana, families.anas)

    news = since(families.database, Actor(families.ana, families.anas), job)
    assert news and news.finished
    assert seen(news.events) == [
        (1, "queued", 0, None), (2, "running", 1, None), (3, "queued", 1, "unavailable"),
        (4, "running", 2, None), (5, "completed", 2, None),
    ]  # fmt: skip
    times = [event.at for event in news.events]
    assert times == sorted(times)
    later = since(families.database, Actor(families.ana, families.anas), job, 3)
    assert later and [event.number for event in later.events] == [4, 5]
    assert since(families.database, Actor(families.ana, families.anas), job, 5) == JobNews(True, ())


def test_asking_again_changes_nothing(families: Families) -> None:
    target = uuid4()
    for _ in range(2):
        ask(families, families.ana, families.anas, target=target)
    assert families.admin(STORY) == ["1 queued 0 "]


def test_a_lost_worker_is_part_of_the_history(families: Families, job: UUID) -> None:
    for attempt in (1, 2, 3):
        assert claimed(families, lease=-1) == attempt
    assert claimed(families) is None
    assert families.admin(STORY)[-2:] == ["4 running 3 ", "5 failed 3 worker_lost"]
    assert since(families.database, Actor(families.ana, families.anas), job, 5) == JobNews(True, ())


def test_a_change_that_is_cancelled_leaves_no_event(families: Families, job: UUID) -> None:
    claimed(families)
    with pytest.raises(ZeroDivisionError), families.worker(families.ana, families.anas) as worker:
        assert worker.execute(FINISH, {"id": job, "attempt": 1}).scalar_one()
        raise ZeroDivisionError
    assert families.admin(STORY) == ["1 queued 0 ", "2 running 1 "]
    assert finish(families, job, 1)
    assert families.admin(STORY)[-1] == "3 completed 1 "


def test_the_times_follow_the_numbers_even_after_a_slow_transaction(families: Families, job: UUID) -> None:
    with families.worker() as slow:
        slow.execute(text("SELECT now()"))
        claimed(families)
        slow.execute(GIVE_UP, {"id": job, "attempt": 1, "failure": "unavailable", "retry_in": None})
    news = since(families.database, Actor(families.ana, families.anas), job)
    assert news and len(news.events) == 3
    assert news.events[1].at < news.events[2].at


def test_what_is_not_finished_is_not_seen(families: Families, job: UUID) -> None:
    claimed(families)
    ana = Actor(families.ana, families.anas)
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"id": job, "attempt": 1})
        news = since(families.database, ana, job, 1)
        assert news and (news.finished, seen(news.events)) == (False, [(2, "running", 1, None)])
    news = since(families.database, ana, job, 2)
    assert news and (news.finished, seen(news.events)) == (True, [(3, "completed", 1, None)])


def test_only_the_person_who_asked_sees_it(families: Families) -> None:
    add_child = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id"
    leo, mia = (
        UUID(str(families.admin(add_child, space=families.anas, alias=alias)[0])) for alias in ("Leo", "Mia")
    )
    join = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :person, 'guardian')"
    families.admin(join, space=families.anas, person=families.ben)
    job = ask(families, families.ana, families.anas, leo)
    assert job
    who = Actor(families.ana, families.anas, leo)
    assert since(families.database, who, job) is not None
    for other in (
        Actor(families.ana, families.anas, mia),
        Actor(families.ana, families.anas),
        Actor(families.ana),
        Actor(families.ben, families.anas, leo),
        Actor(families.ben, families.bens),
    ):
        assert since(families.database, other, job) is None, other
    assert since(families.database, who, uuid4()) is None
    families.admin("UPDATE iam.memberships SET revoked_at = now() WHERE user_id = :who", who=families.ana)
    assert since(families.database, who, job) is None


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT * FROM ops.job_events",
        "DELETE FROM ops.job_events",
        "UPDATE ops.job_events SET state = 'completed'",
        "INSERT INTO ops.job_events (workspace_id, job_id, number, state, attempt) "
        "SELECT iam.allowed_workspace(), uuidv7(), 1, 'queued', 0",
    ],
)
def test_the_application_has_no_right_on_the_table(families: Families, job: UUID, statement: str) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(text(statement))


def test_an_event_is_never_changed_and_goes_with_its_job(families: Families, job: UUID) -> None:
    with connect("learniverse_owner", families.database).begin() as owner:
        assert owner.execute(text("UPDATE ops.job_events SET state = 'failed'")).rowcount == 0
        assert owner.execute(text("DELETE FROM ops.job_events")).rowcount == 0
    assert families.admin(STORY) == ["1 queued 0 "]
    families.admin("DELETE FROM ops.jobs")
    assert families.admin(STORY) == []


class Child:
    """Leo, signed in, with a job, and the API behind a real address."""

    def __init__(self, database: str, browser: TestClient, provider: FakeProvider) -> None:
        self.families, self.browser = Families(database), browser
        sign_in(browser, provider)
        adult = UUID(browser.get(ME).json()["id"])
        home = open_family(browser)
        self.child = UUID(add(browser, home, "Leo"))
        self.mia = add(browser, home, "Mia")
        self.home = home
        enter(browser, home, str(self.child))
        self.who = (adult, UUID(home.split("/")[4]), self.child)
        job = ask(self.families, *self.who)
        assert job
        self.job = job
        self.cookies = {"learniverse_session": browser.cookies["learniverse_session"]}

    def finish(self, attempt: int) -> bool:
        return finish(self.families, self.job, attempt, *self.who)


@pytest.fixture
def child(migrated: str, browser: TestClient, provider: FakeProvider) -> Child:
    return Child(migrated, browser, provider)


@pytest.fixture
def address(migrated: str, provider: FakeProvider) -> Iterator[str]:
    settings = OidcSettings(PUBLIC, ISSUER, INTERNAL, CLIENT_ID, CLIENT_SECRET)
    app = build(
        url("learniverse_app", migrated),
        settings,
        FakeRenderer(),
        FakeEncoder(),
        Voices(FakeSpeaker(), FakeListener()),
        "fixture",
        FakeEngine(),
        provider.transport,
    )
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="warning", timeout_graceful_shutdown=1))
    thread = threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    thread.join(10)


@contextmanager
def follow(address: str, child: Child, after: int = 0) -> Iterator[tuple[httpx2.Response, Iterator[str]]]:
    headers = {"Last-Event-ID": str(after)} if after else {}
    path = f"{address}/api/v1/jobs/{child.job}/events"
    with (
        httpx2.Client(cookies=child.cookies, timeout=10) as client,
        client.stream("GET", path, headers=headers) as response,
    ):
        yield response, response.iter_lines()


def states(lines: Iterator[str], count: int | None = None) -> list[tuple[int, str]]:
    """The next events. Without a count, all of them until the server ends the stream."""
    found = []
    for line in lines:
        if line.startswith("data: "):
            event = json.loads(line.removeprefix("data: "))
            found.append((event["number"], event["state"]))
            if len(found) == count:
                break
    return found


def test_somebody_follows_until_the_end(address: str, child: Child) -> None:
    with follow(address, child) as (response, lines):
        assert response.headers["content-type"].startswith("text/event-stream")
        assert "no-store" in response.headers.get_list("cache-control", split_commas=True)
        assert states(lines, 1) == [(1, "queued")]
        assert claimed(child.families) == 1
        assert states(lines, 1) == [(2, "running")]
        assert child.finish(1)
        assert states(lines) == [(3, "completed")]
    with follow(address, child, after=3) as (response, _):
        assert (response.status_code, response.headers["cache-control"]) == (204, "no-store")


def test_somebody_who_was_cut_receives_what_they_missed_once(address: str, child: Child) -> None:
    with follow(address, child) as (_, lines):
        assert states(lines, 1) == [(1, "queued")]
    assert claimed(child.families) == 1
    give_up(child.families, child.job, 1)
    with follow(address, child, after=1) as (_, lines):
        assert states(lines, 2) == [(2, "running"), (3, "queued")]
        assert claimed(child.families) == 2
        assert child.finish(2)
        assert states(lines) == [(4, "running"), (5, "completed")]


def test_a_sign_out_ends_a_stream_that_is_open(address: str, child: Child) -> None:
    with follow(address, child) as (_, lines):
        assert states(lines, 1) == [(1, "queued")]
        child.browser.post(LOGOUT, headers=SAME_ORIGIN)
        assert claimed(child.families) == 1
        assert states(lines) == []


def test_a_sibling_and_a_stranger_find_nothing(child: Child, provider: FakeProvider) -> None:
    path = f"/api/v1/jobs/{child.job}/events"
    child.browser.post(LOGOUT, headers=SAME_ORIGIN)
    assert child.browser.get(path).status_code == 401
    sign_in(child.browser, provider)
    adult = child.browser.get(path)
    enter(child.browser, child.home, child.mia)
    sibling, unknown = child.browser.get(path), child.browser.get(f"/api/v1/jobs/{uuid4()}/events")
    for refused in (adult, sibling, unknown):
        assert (refused.status_code, refused.json()["code"]) == (404, "no_such_job")


def test_people_who_wait_do_not_block_the_others(address: str, child: Child) -> None:
    """More readers than the database connections of the process."""

    async def told() -> int:
        path = f"/api/v1/jobs/{child.job}/events"
        limits = httpx2.Limits(max_connections=50)
        async with (
            httpx2.AsyncClient(base_url=address, cookies=child.cookies, timeout=10, limits=limits) as client,
            asyncio.timeout(8),
        ):
            requests = [client.build_request("GET", path) for _ in range(40)]
            streams = await asyncio.gather(*(client.send(request, stream=True) for request in requests))
            answer = await client.get("/api/v1/me")
            await asyncio.gather(*(stream.aclose() for stream in streams))
            return answer.status_code

    assert asyncio.run(told()) == 200
