"""An address becomes a document of one child, when the family opened the door and while it is open."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from learniverse.adapters.postgres.connection import async_engine
from learniverse.entrypoints.worker import create_opener
from learniverse.modules.ingest.public import Fetched, Unopened
from tests.fakes.extractor import FakeExtractor
from tests.fakes.fetcher import FakeFetcher
from tests.fakes.oidc import FakeProvider
from tests.fakes.pictures import HOME, PDF, exif, jpeg
from tests.fakes.visitor import sign_in
from tests.integration.conftest import url
from tests.integration.test_briefs import refusal
from tests.integration.test_documents import send
from tests.integration.test_profiles import SAME_ORIGIN, add, open_family
from tests.integration.test_readings import admin, ask
from tests.integration.test_readings import work as read
from tests.integration.test_search import found

GIVEN = "https://school.example/paper.pdf"
NOW = "UPDATE ops.jobs SET due_at = now()"


@pytest.fixture
def profiles(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def web(profiles: str) -> str:
    """Where the door of this family is."""
    return profiles.replace("/profiles", "/web")


@pytest.fixture
def leo(browser: TestClient, profiles: str) -> str:
    return f"{profiles}/{add(browser, profiles, 'Leo')}/documents"


@pytest.fixture
def fetcher() -> FakeFetcher:
    return FakeFetcher()


def turn(browser: TestClient, web: str, opens: str) -> dict[str, Any]:
    answer = browser.put(web, json={"opens": opens}, headers=SAME_ORIGIN)
    assert answer.status_code == 200, answer.text
    told: dict[str, Any] = answer.json()
    return told


def give(browser: TestClient, leo: str, address: str = GIVEN) -> Response:
    return browser.post(f"{leo}/imports", json={"address": address}, headers=SAME_ORIGIN)


def work(database: str, fetcher: FakeFetcher) -> bool:
    """One turn of the real worker, with its own role. False when nothing waits."""

    async def once() -> bool:
        engine = async_engine(url("learniverse_worker", database))
        try:
            return await create_opener(engine, fetcher).once()
        finally:
            await engine.dispose()

    return asyncio.run(once())


def last(browser: TestClient, leo: str) -> tuple[str, str | None]:
    told = browser.get(f"{leo}/imports").json()[0]
    return told["state"], told["failure"]


def test_while_the_door_is_closed_nothing_is_asked(
    browser: TestClient, migrated: str, leo: str, fetcher: FakeFetcher
) -> None:
    assert refusal(give(browser, leo)) == (409, "web_closed")
    assert browser.get(f"{leo}/imports").json() == []
    assert not work(migrated, fetcher)
    assert fetcher.asked == []


def test_an_address_becomes_a_document_that_says_where_it_comes_from(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    answer = give(browser, leo, f"  {GIVEN}#page=2 ")
    assert answer.status_code == 202, answer.text
    asked = answer.json()
    assert (asked["address"], asked["state"], asked["document_id"]) == (GIVEN, "queued", None)
    states: list[tuple[str, str | None]] = []
    fetcher.meanwhile = lambda: states.append(last(browser, leo))
    assert work(migrated, fetcher)
    assert (fetcher.asked, states) == ([GIVEN], [("running", None)])
    [told] = browser.get(f"{leo}/imports").json()
    [document] = browser.get(leo).json()
    assert (told["id"], told["state"], told["failure"]) == (asked["id"], "completed", None)
    assert (told["address"], told["opened_address"]) == (GIVEN, fetcher.brings.address)
    assert told["document_id"] == document["id"]
    assert told["asked_at"] <= told["opened_at"]
    assert browser.get(f"{leo}/{document['id']}/content").content == PDF
    assert not work(migrated, fetcher)


def test_a_photo_loses_what_a_photo_that_is_sent_loses(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    fetcher.brings = Fetched("https://school.example/a.jpg", "image/jpeg", jpeg(40, 30, exif()))
    assert work(migrated, fetcher)
    [document] = browser.get(leo).json()
    assert (document["kind"], document["width"], document["height"]) == ("image/jpeg", 30, 40)
    assert HOME not in browser.get(f"{leo}/{document['id']}/content").content


def test_the_words_of_a_web_page_are_a_document_like_the_others(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    words = "Le gâteau\nLéa le coupe en quatre.\nIl en reste 3/4."
    turn(browser, web, "given")
    give(browser, leo)
    fetcher.brings = Fetched("https://school.example/cake", "text/plain", words.encode())
    assert work(migrated, fetcher)
    [document] = browser.get(leo).json()
    assert (document["kind"], document["size"], document["width"]) == (
        "text/plain",
        len(words.encode()),
        None,
    )
    kept = browser.get(f"{leo}/{document['id']}/content")
    assert kept.content.decode() == words
    assert kept.headers["content-type"] == "text/plain; charset=utf-8"
    assert kept.headers["content-disposition"] == (f'attachment; filename="learniverse-{document["id"]}.txt"')
    reading = f"{leo}/{document['id']}/reading"
    extractor = FakeExtractor()
    ask(browser, reading)
    assert read(migrated, extractor)
    assert extractor.received == [], "nothing is opened: these are words already"
    told = browser.get(reading).json()
    assert [[line["text"] for line in page] for page in told["pages"]] == [words.split("\n")]
    assert found(browser, leo, "quatre") == [(document["id"], 0)]


def test_a_book_in_one_web_page_says_that_it_is_too_long(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    fetcher.brings = Fetched(GIVEN, "text/plain", b"word " * 99_999 + b"end")
    assert work(migrated, fetcher)
    reading = f"{leo}/{browser.get(leo).json()[0]['id']}/reading"
    ask(browser, reading)
    assert read(migrated, FakeExtractor())
    told = browser.get(reading).json()
    assert (told["state"], told["failure"]) == ("failed", "too_many_pages")


def test_a_file_that_is_there_already_is_not_kept_twice(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    sent = send(browser, leo, PDF, "application/pdf").json()
    turn(browser, web, "given")
    give(browser, leo)
    assert work(migrated, fetcher)
    assert browser.get(leo).json() == [sent]
    assert browser.get(f"{leo}/imports").json()[0]["document_id"] == sent["id"]


def test_closed_after_the_question_nothing_leaves(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    turn(browser, web, "closed")
    assert work(migrated, fetcher)
    assert fetcher.asked == []
    assert last(browser, leo) == ("failed", "web_closed")


def test_closed_while_the_page_comes_nothing_is_kept(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    fetcher.meanwhile = lambda: turn(browser, web, "closed")
    assert work(migrated, fetcher)
    assert last(browser, leo) == ("failed", "web_closed")
    assert browser.get(leo).json() == []


@pytest.mark.parametrize("code", ["not_public", "refused_by_site", "no_text", "web_not_set_up"])
def test_a_refusal_is_told_and_another_question_is_possible(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher, code: Unopened
) -> None:
    turn(browser, web, "given")
    first = give(browser, leo).json()
    fetcher.refuses = code
    assert work(migrated, fetcher)
    assert last(browser, leo) == ("failed", code)
    assert not work(migrated, fetcher), "the same answer would come back"
    again = give(browser, leo).json()
    assert again["id"] != first["id"]
    fetcher.refuses = None
    assert work(migrated, fetcher)
    assert [told["state"] for told in browser.get(f"{leo}/imports").json()] == ["completed", "failed"]


@pytest.mark.parametrize(
    ("kind", "content", "code"),
    [
        ("application/pdf", b"<html>", "not_that_type"),
        ("application/pdf", PDF[:-9], "unreadable"),
        ("image/jpeg", jpeg(40, 30, after=bytes(15_000_000)), "too_large"),
        ("text/html", b"<html>", "unknown_type"),
        ("text/plain", PDF, "not_that_type"),
        ("text/plain", b"a" * 1_000_001, "too_large"),
    ],
    ids=["lies", "cut", "photo", "page", "text", "long"],
)
def test_what_comes_is_examined_like_a_file_that_is_sent(
    browser: TestClient,
    migrated: str,
    web: str,
    leo: str,
    fetcher: FakeFetcher,
    kind: str,
    content: bytes,
    code: str,
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    fetcher.brings = Fetched(GIVEN, kind, content)
    assert work(migrated, fetcher)
    assert last(browser, leo) == ("failed", code)
    assert browser.get(leo).json() == []


def test_the_same_file_of_another_child_is_not_theirs(
    browser: TestClient, migrated: str, web: str, leo: str, profiles: str, fetcher: FakeFetcher
) -> None:
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}/documents"
    hers = send(browser, mia, PDF, "application/pdf").json()
    turn(browser, web, "given")
    give(browser, leo)
    assert work(migrated, fetcher)
    [document] = browser.get(leo).json()
    assert browser.get(f"{leo}/imports").json()[0]["document_id"] == document["id"] != hers["id"]


def test_when_the_fetcher_is_stopped_the_worker_tries_three_times(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    fetcher.stopped = True
    for state in (("queued", None), ("queued", None), ("failed", "unavailable")):
        admin(migrated, NOW)
        assert work(migrated, fetcher)
        assert last(browser, leo) == state


def test_a_family_that_is_full_is_told(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    admin(
        migrated,
        """INSERT INTO content.documents (workspace_id, profile_id, digest, kind, content)
           SELECT workspace_id, id, lpad(n::text, 64, '0'), 'application/pdf', '%PDF-'
           FROM learn.profiles, generate_series(1, 200) AS n""",
    )
    assert work(migrated, fetcher)
    assert last(browser, leo) == ("failed", "no_room")
    assert admin(migrated, "SELECT count(*) FROM content.documents") == [200]


def test_a_click_twice_is_one_question(
    browser: TestClient, migrated: str, web: str, leo: str, profiles: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda _: give(browser, leo), range(4)))
    assert {answer.status_code for answer in answers} <= {202, 503}
    first = give(browser, leo).json()
    assert {answer.json()["id"] for answer in answers if answer.status_code == 202} <= {first["id"]}
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}/documents"
    assert give(browser, mia).json()["id"] != first["id"]
    assert give(browser, leo, GIVEN + "?other").json()["id"] != first["id"]
    assert work(migrated, fetcher)
    assert give(browser, leo).json()["id"] != first["id"], "asked again on purpose, once it is done"


def test_a_day_has_a_limit(browser: TestClient, migrated: str, web: str, leo: str) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    admin(
        migrated,
        """INSERT INTO content.imports (workspace_id, id, profile_id, address)
           SELECT workspace_id, uuidv7(), id, 'https://a.example/' || n
           FROM learn.profiles, generate_series(1, 49) AS n""",
    )
    assert refusal(give(browser, leo, GIVEN + "?more")) == (409, "too_many_today")
    assert give(browser, leo).status_code == 202, "the one that waits is not a new one"
    admin(migrated, "UPDATE content.imports SET asked_at = now() - interval '25 hours'")
    assert give(browser, leo, GIVEN + "?more").status_code == 202


@pytest.mark.parametrize("address", ["", "school.example", "https://me:secret@school.example/", "a" * 9000])
def test_what_is_not_an_address_is_refused_at_once(
    browser: TestClient, migrated: str, web: str, leo: str, address: str
) -> None:
    turn(browser, web, "given")
    answer = give(browser, leo, address)
    assert refusal(answer) == (422, "invalid_request")
    assert "secret" not in answer.text
    assert admin(migrated, "SELECT count(*) FROM content.imports") == [0]


def test_an_address_is_forgotten_for_its_own_child_only(
    browser: TestClient, migrated: str, web: str, leo: str, profiles: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    asked = give(browser, leo).json()["id"]
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}/documents"
    assert browser.delete(f"{mia}/imports/{asked}", headers=SAME_ORIGIN).status_code == 204
    assert [told["id"] for told in browser.get(f"{leo}/imports").json()] == [asked]
    browser.delete(f"{leo}/imports/{asked}", headers=SAME_ORIGIN)
    assert work(migrated, fetcher)
    assert (fetcher.asked, admin(migrated, "SELECT failure FROM ops.jobs")) == ([], ["import_gone"])


def test_an_address_can_be_forgotten_until_it_has_a_document_then_goes_with_it(
    browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher
) -> None:
    turn(browser, web, "given")
    forgotten = f"{leo}/imports/{give(browser, leo).json()['id']}"
    fetcher.meanwhile = lambda: browser.delete(forgotten, headers=SAME_ORIGIN)
    assert work(migrated, fetcher)
    assert (browser.get(f"{leo}/imports").json(), browser.get(leo).json()) == ([], [])
    assert admin(migrated, "SELECT failure FROM ops.jobs") == ["import_gone"]
    fetcher.meanwhile = lambda: None
    kept = give(browser, leo).json()["id"]
    assert work(migrated, fetcher)
    assert browser.delete(f"{leo}/imports/{kept}", headers=SAME_ORIGIN).status_code == 204
    [told] = browser.get(f"{leo}/imports").json()
    assert told["id"] == kept, "a document never loses where it comes from"
    browser.delete(f"{leo}/{told['document_id']}", headers=SAME_ORIGIN)
    assert browser.get(f"{leo}/imports").json() == []


def test_the_log_has_no_address(
    browser: TestClient,
    migrated: str,
    web: str,
    leo: str,
    fetcher: FakeFetcher,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    turn(browser, web, "given")
    give(browser, leo)
    fetcher.refuses = "not_found"
    assert work(migrated, fetcher)
    assert "not_found" in caplog.text
    assert "school" not in caplog.text
