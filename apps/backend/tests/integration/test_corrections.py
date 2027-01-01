"""What an adult writes instead of a line that was read badly. Nobody erases what they have not seen."""

import asyncio
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.readings import PostgresReadings
from learniverse.modules.ingest.public import Correction, LineChanged, Place
from tests.fakes.extractor import PAGES, FakeExtractor
from tests.fakes.oidc import FakeProvider
from tests.fakes.pictures import jpeg
from tests.fakes.visitor import sign_in
from tests.integration.conftest import url
from tests.integration.test_briefs import refusal
from tests.integration.test_documents import send
from tests.integration.test_profiles import SAME_ORIGIN, add, enter
from tests.integration.test_readings import admin, ask, profiles, reading, work

__all__ = ["profiles", "reading"]
KEPT = "SELECT count(*) FROM content.corrections"


@pytest.fixture
def lines(browser: TestClient, migrated: str, reading: str) -> str:
    """The address of the lines of a text that was read."""
    told = ask(browser, reading)
    assert work(migrated, FakeExtractor())
    return f"{reading}/{told['id']}/lines"


def correct(browser: TestClient, line: str, text: str | None, after: str | None = None) -> Response:
    return browser.put(line, json={"after": after, "text": text}, headers=SAME_ORIGIN)


def kept(browser: TestClient, lines: str) -> list[dict[str, Any]]:
    told: list[dict[str, Any]] = browser.get(lines.split("/reading/")[0] + "/reading").json()["corrections"]
    return told


def test_a_line_is_corrected_and_what_was_read_stays(browser: TestClient, lines: str) -> None:
    assert kept(browser, lines) == []
    answer = correct(browser, f"{lines}/0/1", "Combien de parts égales ?")
    assert answer.status_code == 200, answer.text
    assert answer.headers["cache-control"] == "no-store"
    first = answer.json()
    assert first == {"page": 0, "line": 1, "text": "Combien de parts égales ?", "version": first["version"]}
    other = correct(browser, f"{lines}/1/0", "Page 3").json()
    assert kept(browser, lines) == [first, other]
    told = browser.get(lines.split("/reading/")[0] + "/reading").json()
    assert told["pages"] == [[vars(line) for line in page] for page in PAGES]


def test_the_second_adult_is_told_and_erases_nothing(browser: TestClient, lines: str) -> None:
    """Both had the same text in front of them."""
    line = f"{lines}/0/1"
    first = correct(browser, line, "Combien font 1/6 ?").json()
    assert refusal(correct(browser, line, "Combien font 1/8 ?")) == (409, "line_changed")
    assert kept(browser, lines) == [first]
    second = correct(browser, line, "Combien font 1/8 ?", first["version"]).json()
    assert second["version"] != first["version"]
    assert refusal(correct(browser, line, "Combien font 1/6 ?", first["version"])) == (409, "line_changed")
    assert refusal(correct(browser, line, "Encore", str(uuid4()))) == (409, "line_changed")
    assert kept(browser, lines) == [second]


def test_a_version_of_another_line_opens_nothing(browser: TestClient, lines: str) -> None:
    first = correct(browser, f"{lines}/0/0", "Une").json()
    assert refusal(correct(browser, f"{lines}/0/1", "Deux", first["version"])) == (409, "line_changed")
    assert kept(browser, lines) == [first]


def test_the_same_words_sent_again_are_the_same_correction(browser: TestClient, lines: str) -> None:
    """The answer was lost, or both adults wrote the same."""
    line = f"{lines}/0/0"
    first = correct(browser, line, "Léa partage une tarte.").json()
    assert correct(browser, line, "Léa partage une tarte.").json() == first
    gone = correct(browser, line, None, first["version"]).json()
    assert correct(browser, line, None, first["version"]).json() == gone


def test_each_text_has_its_own_corrections(browser: TestClient, migrated: str, lines: str) -> None:
    documents = lines.split("/documents/")[0] + "/documents"
    other = send(browser, documents, jpeg()).json()["id"]
    second = f"{documents}/{other}/reading"
    told = ask(browser, second)
    assert work(migrated, FakeExtractor())
    first = correct(browser, f"{lines}/0/0", "Une").json()
    assert kept(browser, f"{second}/{told['id']}/lines") == []
    assert kept(browser, lines) == [first]


def test_a_line_is_left_out_then_put_back(browser: TestClient, lines: str) -> None:
    line = f"{lines}/0/0"
    gone = correct(browser, line, None)
    assert (gone.status_code, gone.json()["text"]) == (200, None)
    back = correct(browser, line, PAGES[0][0].text, gone.json()["version"]).json()
    assert kept(browser, lines) == [back]


@pytest.mark.parametrize(
    ("sent", "text"),
    [
        ("  Combien\u00a0?\r\n\tDeux\u202f: ", "Combien ? Deux :"),
        ("par\u00adta\u200bge\u202e", "partage"),
        ("cafe\u0301", "café"),
        ("x" * 5_000, "x" * 5_000),
    ],
)
def test_what_was_pasted_becomes_one_plain_line(
    browser: TestClient, lines: str, sent: str, text: str
) -> None:
    assert correct(browser, f"{lines}/0/0", sent).json()["text"] == text


# The last two: too long before the spaces are joined, and too long once each sign is written in two.
@pytest.mark.parametrize("text", ["", " \u00a0\u200b ", "x" * 5_001, 12, "x" + " " * 5_000, "\u0958" * 5_000])
def test_what_is_not_a_line_is_refused(browser: TestClient, lines: str, text: Any) -> None:
    assert refusal(correct(browser, f"{lines}/0/0", text)) == (422, "invalid_request")
    assert kept(browser, lines) == []


def test_a_field_that_is_not_known_is_refused(browser: TestClient, lines: str) -> None:
    sent = {"after": None, "text": "Une", "page": 1}
    assert refusal(browser.put(f"{lines}/0/0", json=sent, headers=SAME_ORIGIN)) == (422, "invalid_request")


@pytest.mark.parametrize("where", ["0/2", "1/1", "2/0", "149/4999"])
def test_a_line_that_was_never_read(browser: TestClient, lines: str, where: str) -> None:
    assert refusal(correct(browser, f"{lines}/{where}", "Une")) == (404, "no_such_line")


@pytest.mark.parametrize("where", ["-1/0", "0/-1", "0/first", "150/0", "0/5000", "99999999999/0"])
def test_an_address_that_is_not_a_line(browser: TestClient, lines: str, where: str) -> None:
    assert refusal(correct(browser, f"{lines}/{where}", "Une")) == (422, "invalid_request")


def test_nothing_is_corrected_before_the_end(browser: TestClient, migrated: str, reading: str) -> None:
    lines = f"{reading}/{ask(browser, reading)['id']}/lines"
    assert refusal(correct(browser, f"{lines}/0/0", "Une")) == (404, "no_such_line")
    assert refusal(correct(browser, f"{reading}/{uuid4()}/lines/0/0", "Une")) == (404, "no_such_line")
    assert admin(migrated, KEPT) == [0]


def test_only_the_adults_of_the_family(
    browser: TestClient, migrated: str, provider: FakeProvider, lines: str
) -> None:
    line, children = f"{lines}/0/0", lines.split("/profiles/")[0] + "/profiles"
    first = correct(browser, line, "Une").json()
    child = lines.split("/documents/")[0].split("/")[-1]

    def attempt(address: str = line) -> tuple[int, str]:
        return refusal(correct(browser, address, "Deux", first["version"]))

    sister = line.replace(child, add(browser, children, "Mia"))
    assert attempt(sister) == (404, "no_such_line")
    document = line.split("/documents/")[1].split("/")[0]
    assert attempt(line.replace(document, str(uuid4()))) == (404, "no_such_line")
    assert refusal(browser.put(line, json={"after": None, "text": "x"})) == (403, "foreign_origin")
    enter(browser, children, child)
    assert attempt() == (403, "adult_only")
    sign_in(browser, provider, "somebody-else")
    assert attempt() == (404, "no_such_profile")
    browser.cookies.clear()
    assert attempt() == (401, "not_signed_in")
    assert admin(migrated, "SELECT text FROM content.corrections") == ["Une"]


def test_a_correction_goes_with_its_document(browser: TestClient, migrated: str, lines: str) -> None:
    correct(browser, f"{lines}/0/0", "Une")
    assert browser.delete(lines.split("/reading/")[0], headers=SAME_ORIGIN).status_code == 204
    assert admin(migrated, KEPT) == [0]


def together(database: str, lines: str, after: UUID | None) -> list[Any]:
    """Eight corrections of one line, each on its own connection."""
    [space] = admin(database, "SELECT id FROM iam.workspaces")
    [person] = admin(database, "SELECT id FROM iam.users")
    child, document, which = (UUID(lines.split("/")[at]) for at in (-6, -4, -2))
    place = Place(child, document, which, 0, 0)

    async def all_of_them() -> list[Any]:
        engine = async_engine(url("learniverse_app", database))
        try:
            readings = PostgresReadings(Transactions(engine))
            sent = [
                readings.correct(Actor(person, space), place, f"{after} {number}", after)
                for number in range(8)
            ]
            return await asyncio.gather(*sent, return_exceptions=True)
        finally:
            await engine.dispose()

    return asyncio.run(all_of_them())


def test_at_the_same_moment_one_is_kept_and_the_others_are_told(
    browser: TestClient, migrated: str, lines: str
) -> None:
    for again in (False, True):
        seen = UUID(kept(browser, lines)[0]["version"]) if again else None
        answers = together(migrated, lines, seen)
        [winner] = [answer for answer in answers if isinstance(answer, Correction)]
        assert [type(answer) for answer in answers].count(LineChanged) == 7
        assert [(one["text"], one["version"]) for one in kept(browser, lines)] == [
            (winner.text, str(winner.version))
        ]
