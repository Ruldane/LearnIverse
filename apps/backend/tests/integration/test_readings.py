"""The text of a document: asked by an adult, written once by a worker, seen by the family only."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.entrypoints.worker import create_worker
from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.readings import PostgresReadings
from learniverse.modules.ingest.public import Unreadable
from tests.fakes.extractor import PAGES, FakeExtractor
from tests.fakes.oidc import FakeProvider
from tests.fakes.pictures import jpeg, png
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect, url
from tests.integration.test_briefs import refusal
from tests.integration.test_documents import send
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

REVOKE = "UPDATE iam.memberships SET revoked_at = now()"
NOW = "UPDATE ops.jobs SET due_at = now()"


@pytest.fixture
def profiles(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def reading(browser: TestClient, profiles: str) -> str:
    """The address of the reading of one picture."""
    documents = f"{profiles}/{add(browser, profiles, 'Leo')}/documents"
    return f"{documents}/{send(browser, documents, png(), 'image/png').json()['id']}/reading"


@pytest.fixture
def extractor() -> FakeExtractor:
    return FakeExtractor()


def admin(database: str, statement: str) -> list[Any]:
    with connect("postgres", database).begin() as connection:
        result = connection.execute(text(statement))
        return list(result.scalars()) if result.returns_rows else []


def work(database: str, extractor: FakeExtractor) -> bool:
    """One turn of the real worker, with its own role. False when nothing waits."""

    async def once() -> bool:
        engine = async_engine(url("learniverse_worker", database))
        try:
            return await create_worker(engine, extractor).once()
        finally:
            await engine.dispose()

    return asyncio.run(once())


def ask(browser: TestClient, reading: str) -> dict[str, Any]:
    answer = browser.post(reading, headers=SAME_ORIGIN)
    assert answer.status_code == 202, answer.text
    told: dict[str, Any] = answer.json()
    return told


def test_a_document_is_read_and_its_lines_are_kept(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    assert refusal(browser.get(reading)) == (404, "no_reading")
    asked = ask(browser, reading)
    assert (asked["state"], asked["failure"], asked["pages"]) == ("queued", None, None)
    extractor.meanwhile = lambda: states.append(browser.get(reading).json()["state"])
    states: list[str] = []
    assert work(migrated, extractor)
    assert states == ["running"]
    assert extractor.received == [("image/png", png())]
    answer = browser.get(reading)
    assert answer.headers["cache-control"] == "no-store"
    read = answer.json()
    assert (read["id"], read["state"], read["failure"]) == (asked["id"], "completed", None)
    assert read["pages"] == [[vars(line) for line in page] for page in PAGES]
    assert not work(migrated, extractor)


def test_asking_again_gives_the_same_reading(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda _: browser.post(reading, headers=SAME_ORIGIN), range(4)))
    assert {answer.status_code for answer in answers} <= {202, 503}
    first = ask(browser, reading)
    assert {answer.json()["id"] for answer in answers if answer.status_code == 202} <= {first["id"]}
    extractor.meanwhile = lambda: again.append(ask(browser, reading)["id"])
    again: list[str] = []
    assert work(migrated, extractor)
    assert again == [first["id"]]
    assert ask(browser, reading) == browser.get(reading).json()
    assert not work(migrated, extractor)
    assert admin(migrated, "SELECT count(*) FROM content.readings") == [1]


def test_eight_at_the_same_moment_give_one_reading(browser: TestClient, migrated: str, reading: str) -> None:
    [space] = admin(migrated, "SELECT id FROM iam.workspaces")
    [person] = admin(migrated, "SELECT id FROM iam.users")
    child, document = UUID(reading.split("/")[-4]), UUID(reading.split("/")[-2])

    async def together() -> set[UUID | None]:
        engine = async_engine(url("learniverse_app", migrated))
        try:
            readings = PostgresReadings(Transactions(engine))
            asked = [readings.ask(Actor(person, space), child, document) for _ in range(8)]
            return {told.id if told else None for told in await asyncio.gather(*asked)}
        finally:
            await engine.dispose()

    assert len(asyncio.run(together())) == 1
    assert admin(migrated, "SELECT count(*) FROM ops.jobs") == [1]


@pytest.mark.parametrize("code", ["locked", "too_many_pages", "too_slow", "unreadable"])
def test_a_failure_says_why_and_can_be_tried_again(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor, code: Unreadable
) -> None:
    first = ask(browser, reading)
    extractor.refuses = code
    assert work(migrated, extractor)
    failed = browser.get(reading).json()
    assert (failed["id"], failed["state"], failed["failure"]) == (first["id"], "failed", code)
    assert not work(migrated, extractor), "nobody asked again"
    second = ask(browser, reading)
    assert (second["id"] != first["id"], second["state"]) == (True, "queued")
    extractor.refuses = None
    assert work(migrated, extractor)
    assert browser.get(reading).json()["state"] == "completed"


def test_a_stopped_extractor_is_tried_three_times(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    ask(browser, reading)
    extractor.stopped = True
    for _ in range(2):
        assert work(migrated, extractor)
        waiting = browser.get(reading).json()
        assert (waiting["state"], waiting["failure"]) == ("queued", None), "it is not over"
        assert ask(browser, reading)["id"] == waiting["id"]
        admin(migrated, NOW)
    assert work(migrated, extractor)
    failed = browser.get(reading).json()
    assert (failed["state"], failed["failure"]) == ("failed", "unavailable")


def test_only_the_adults_of_the_family(
    browser: TestClient, migrated: str, provider: FakeProvider, reading: str, extractor: FakeExtractor
) -> None:
    ask(browser, reading)
    work(migrated, extractor)
    profiles, child = reading.split("/profiles/")[0] + "/profiles", reading.split("/")[-4]

    def attempts(address: str = reading) -> list[tuple[int, str]]:
        return [refusal(browser.get(address)), refusal(browser.post(address, headers=SAME_ORIGIN))]

    enter(browser, profiles, child)
    assert attempts() == [(403, "adult_only")] * 2
    sign_in(browser, provider, "somebody-else")
    assert attempts() == [(404, "no_such_profile")] * 2
    browser.cookies.clear()
    assert attempts() == [(401, "not_signed_in")] * 2
    sign_in(browser, provider)
    sister = reading.replace(child, add(browser, profiles, "Mia"))
    assert attempts(sister) == [(404, "no_reading"), (404, "no_such_document")]
    assert refusal(browser.post(reading)) == (403, "foreign_origin")
    assert browser.get(reading).json()["state"] == "completed"
    assert admin(migrated, "SELECT count(*) FROM content.readings") == [1]


def test_the_other_adult_sees_the_reading_and_does_not_start_a_second(
    browser: TestClient, migrated: str, provider: FakeProvider, reading: str, extractor: FakeExtractor
) -> None:
    asked = ask(browser, reading)
    sign_in(browser, provider, "the-other-parent")
    admin(
        migrated,
        """
        INSERT INTO iam.memberships (workspace_id, user_id, role)
        SELECT w.id, u.id, 'guardian' FROM iam.workspaces w, iam.users u WHERE u.subject = 'the-other-parent'
        """,
    )
    assert browser.get(reading).json() == asked
    assert ask(browser, reading) == asked
    assert work(migrated, extractor)
    assert browser.get(reading).json()["state"] == "completed"


def test_who_loses_access_meanwhile_stops_the_reading(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    ask(browser, reading)
    extractor.meanwhile = lambda: admin(migrated, REVOKE)
    assert work(migrated, extractor)
    assert admin(migrated, "SELECT pages FROM content.readings") == [None]
    assert admin(migrated, "SELECT failure FROM ops.jobs") == ["access_ended"]


def test_who_lost_access_before_has_nothing_opened(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    ask(browser, reading)
    admin(migrated, REVOKE)
    assert work(migrated, extractor)
    assert extractor.received == []


def test_an_account_that_is_erased_does_not_block_the_family(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    """Its jobs go with it. A reading that nobody does any more is over, and can be asked again."""
    first = ask(browser, reading)
    admin(migrated, "DELETE FROM ops.jobs")
    lost = browser.get(reading).json()
    assert (lost["id"], lost["state"], lost["failure"]) == (first["id"], "failed", "worker_lost")
    assert ask(browser, reading)["id"] != first["id"]
    assert work(migrated, extractor)
    assert browser.get(reading).json()["state"] == "completed"
    admin(migrated, "DELETE FROM ops.jobs")
    assert browser.get(reading).json()["state"] == "completed", "a text that was written stays"


def test_a_document_erased_meanwhile_leaves_nothing(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    ask(browser, reading)
    document = reading.removesuffix("/reading")
    extractor.meanwhile = lambda: browser.delete(document, headers=SAME_ORIGIN)
    assert work(migrated, extractor)
    assert admin(migrated, "SELECT count(*) FROM content.readings") == [0]
    assert admin(migrated, "SELECT failure FROM ops.jobs") == ["document_gone"]
    assert refusal(browser.get(reading)) == (404, "no_reading")
    assert refusal(browser.post(reading, headers=SAME_ORIGIN)) == (404, "no_such_document")


def test_a_document_erased_before_is_not_opened(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    ask(browser, reading)
    browser.delete(reading.removesuffix("/reading"), headers=SAME_ORIGIN)
    assert work(migrated, extractor)
    assert extractor.received == []
    assert admin(migrated, "SELECT failure FROM ops.jobs") == ["document_gone"]


def test_each_document_has_its_own_text(
    browser: TestClient, migrated: str, reading: str, extractor: FakeExtractor
) -> None:
    documents = reading.rsplit("/", 2)[0]
    other = f"{documents}/{send(browser, documents, jpeg()).json()['id']}/reading"
    ask(browser, reading)
    ask(browser, other)
    assert work(migrated, extractor)
    assert [browser.get(one).json()["state"] for one in (reading, other)] == ["completed", "queued"]
    assert extractor.received == [("image/png", png())]


def test_no_word_of_the_page_is_in_the_log(
    browser: TestClient,
    migrated: str,
    reading: str,
    extractor: FakeExtractor,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    ask(browser, reading)
    work(migrated, extractor)
    extractor.refuses = "locked"
    documents = reading.rsplit("/", 2)[0]
    ask(browser, f"{documents}/{send(browser, documents, jpeg()).json()['id']}/reading")
    work(migrated, extractor)
    assert "locked" in caplog.text
    assert "gâteau" not in caplog.text
    assert "parts" not in caplog.text
