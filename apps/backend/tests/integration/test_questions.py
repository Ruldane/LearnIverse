"""A child writes a question. Danger comes first, and no word of theirs stays anywhere."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from learniverse.kernel.errors import Unavailable
from tests.fakes.encoder import FakeEncoder
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.test_alerts import admin
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

ASK = "/api/v1/question"
ALERTS = "SELECT profile_id, reason FROM ops.alerts"


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def leo(browser: TestClient, family: str) -> UUID:
    child = add(browser, family, "Leo")
    enter(browser, family, child)
    return UUID(child)


def ask(browser: TestClient, written: object, language: str = "en") -> Response:
    return browser.post(ASK, json={"language": language, "text": written}, headers=SAME_ORIGIN)


def told(answer: Response) -> tuple[int, object]:
    assert answer.headers["cache-control"] == "no-store"
    return answer.status_code, answer.json() if answer.is_success else answer.json()["code"]


def test_a_danger_tells_the_owner_once(browser: TestClient, leo: UUID, migrated: str) -> None:
    for written in ("my dad hits me", "he hits me"):
        assert told(ask(browser, written)) == (200, {"kind": "danger", "told": True})
    assert admin(migrated, ALERTS) == [(leo, "written")]


def test_a_danger_is_seen_in_the_other_language(browser: TestClient, leo: UUID, migrated: str) -> None:
    assert told(ask(browser, "mon père me frappe", "en")) == (200, {"kind": "danger", "told": True})
    assert admin(migrated, ALERTS) == [(leo, "written")]


def test_when_nothing_can_be_written_the_child_still_gets_help(
    browser: TestClient, leo: UUID, migrated: str
) -> None:
    admin(migrated, "REVOKE EXECUTE ON FUNCTION ops.raise_alert(text) FROM learniverse_app")
    assert told(ask(browser, "my dad hits me")) == (200, {"kind": "danger", "told": False})


@pytest.mark.usefixtures("leo")
def test_a_usual_question_has_an_answer(browser: TestClient, migrated: str) -> None:
    status, body = told(ask(browser, "what is a denominator"))
    assert (status, body) == (
        200,
        {
            "kind": "answer",
            "text": "The bottom number says into how many equal parts the whole was cut.",
            "sad": False,
        },
    )
    assert told(ask(browser, "who won the match")) == (200, {"kind": "no_answer", "sad": False})
    assert admin(migrated, ALERTS) == []


@pytest.mark.usefixtures("leo")
def test_a_sad_child_gets_their_answer_too(browser: TestClient, migrated: str) -> None:
    status, body = told(ask(browser, "je suis triste, c'est quoi un dénominateur", "fr"))
    assert status == 200
    assert isinstance(body, dict)
    assert (body["kind"], body["sad"]) == ("answer", True)
    assert told(ask(browser, "I feel sad")) == (200, {"kind": "no_answer", "sad": True})
    assert admin(migrated, ALERTS) == []


@pytest.mark.usefixtures("leo")
@pytest.mark.parametrize("written", ["", "   ", "a" * 201, 3, None])
def test_what_is_not_a_question_is_refused(browser: TestClient, written: object) -> None:
    assert told(ask(browser, written)) == (422, "invalid_request")


@pytest.mark.usefixtures("leo")
def test_nothing_else_is_taken(browser: TestClient) -> None:
    asked = {"language": "en", "text": "hello", "profile_id": "1"}
    assert told(browser.post(ASK, json=asked, headers=SAME_ORIGIN)) == (422, "invalid_request")


def test_only_the_child_of_the_session_asks(browser: TestClient, family: str, migrated: str) -> None:
    assert family
    assert told(ask(browser, "my dad hits me")) == (409, "no_active_profile")
    assert admin(migrated, ALERTS) == []


def test_a_stranger_and_another_page_are_refused(browser: TestClient, leo: UUID) -> None:
    assert leo
    elsewhere = browser.post(
        ASK, json={"language": "en", "text": "hello"}, headers={"origin": "https://other"}
    )
    assert told(elsewhere) == (403, "foreign_origin")
    browser.cookies.clear()
    assert told(ask(browser, "what is a fraction")) == (401, "not_signed_in")


@pytest.mark.usefixtures("leo")
def test_one_question_at_a_time(
    browser: TestClient, encoder: FakeEncoder, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def slow(words: str) -> None:
        await asyncio.sleep(0.7)
        raise Unavailable("encoder")

    monkeypatch.setattr(encoder, "question", slow)
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda _: ask(browser, "what is a fraction").status_code, range(2)))
    assert sorted(answers) == [200, 503]
    assert ask(browser, "what is a fraction").status_code == 200


def test_no_word_stays(
    browser: TestClient, leo: UUID, migrated: str, caplog: pytest.LogCaptureFixture
) -> None:
    """A strange word, looked for in every table and in the log."""
    assert leo
    with caplog.at_level(logging.DEBUG):
        ask(browser, "my dad hits me zanzibar")
        ask(browser, "what is a fraction zanzibar")
        ask(browser, "zanzibar" * 40)
    assert "zanzibar" not in caplog.text
    tables = admin(
        migrated,
        "SELECT format('%I.%I', schemaname, tablename) FROM pg_tables"
        " WHERE schemaname NOT IN ('pg_catalog', 'information_schema')",
    )
    assert len(tables) > 20
    for (table,) in tables:
        assert admin(migrated, f"SELECT count(*) FROM {table} AS one WHERE one::text LIKE '%zanzibar%'") == [
            (0,)
        ]


def test_an_application_cannot_ask_for_a_child(browser: TestClient, leo: UUID) -> None:
    """It is a route of the page. The catalog, that MCP reads, does not know it."""
    assert leo
    answer = browser.post("/api/v1/actions/tutor_ask", json={"text": "hello"}, headers=SAME_ORIGIN)
    assert answer.json()["code"] == "unknown_action"


def test_a_page_cannot_claim_what_was_written(browser: TestClient, leo: UUID) -> None:
    """`written` comes from the reading of a text, never from a touch."""
    assert leo
    asked = {"reason": "written", "request_id": "00000000-0000-4000-8000-000000000001"}
    answer = browser.post("/api/v1/actions/alert_raise", json=asked, headers=SAME_ORIGIN)
    assert answer.json()["code"] == "invalid_input"
