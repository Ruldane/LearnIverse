"""An adult asks for a lesson, reads it and decides, then the child does it. Nobody else has a part in it."""

import asyncio
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.entrypoints.worker import create_writer
from learniverse.modules.labs.public import longer_part
from learniverse.modules.lessons.adapters.facts import WrittenFacts
from learniverse.modules.lessons.adapters.questions import WrittenQuestions
from learniverse.modules.lessons.public import Question
from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect, url
from tests.integration.draft_house import LIMITS, Counting
from tests.integration.families import ACT_AS
from tests.integration.test_lesson_records import as_adult, read
from tests.integration.test_lessons import answer, ask_help, now, rows, start
from tests.integration.test_parity import assistant, by_page
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

WRITTEN = "lesson = '{}', model = 'a', prompt = 'b'"
STRIPS = [(2, 10), (3, 9), (4, 8), (6, 9), (7, 8)]


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def leo(browser: TestClient, family: str) -> str:
    return add(browser, family, "Leo")


def work(database: str) -> None:
    """One turn of the worker that writes lessons, with the invented provider."""

    async def once() -> None:
        engine = async_engine(url("learniverse_worker", database))
        try:
            assert await create_writer(engine, Counting(), LIMITS).once()
        finally:
            await engine.dispose()

    asyncio.run(once())


def told(said: Any) -> Any:
    return said.json() if said.is_success else (said.status_code, said.json()["code"])


def last(browser: TestClient, family: str, child: str) -> Any:
    return told(browser.get(f"{family}/{child}/lesson-draft"))


def ask(browser: TestClient, family: str, child: str, language: str = "en") -> Any:
    address = f"{family}/{child}/lesson-draft"
    return told(browser.post(address, json={"language": language}, headers=SAME_ORIGIN))


def decide(browser: TestClient, family: str, child: str, draft: str, decision: str) -> Any:
    address = f"{family}/{child}/lesson-draft/{draft}/decision"
    return told(browser.put(address, json={"decision": decision}, headers=SAME_ORIGIN))


def written(browser: TestClient, family: str, child: str, database: str) -> Any:
    ask(browser, family, child)
    work(database)
    return last(browser, family, child)


def test_an_adult_reads_all_that_the_child_would_see(
    browser: TestClient, family: str, leo: str, migrated: str
) -> None:
    assert last(browser, family, leo) == (404, "no_draft")
    asked = ask(browser, family, leo)
    assert (asked["state"], asked["lesson"], asked["decision"], asked["invented"]) == (
        "queued",
        None,
        None,
        None,
    )
    work(migrated)
    draft = last(browser, family, leo)
    assert set(draft) == {
        "id", "language", "asked_at", "state", "failure", "decision", "invented", "lesson", "pages",
    }  # fmt: skip
    assert (draft["id"], draft["state"], draft["decision"]) == (asked["id"], "completed", None)
    assert draft["invented"] is True, "the page says that no model wrote it"
    lesson = draft["lesson"]
    [explanation] = lesson["explanations"]
    assert explanation["text"].startswith("Picture two ribbons")
    [source] = explanation["rests_on"]
    assert "parts" in source
    example = lesson["example"]
    assert (example["first"], example["second"], example["longer"]) == (5, 11, "first")
    questions = [question for part in lesson["parts"] for question in part]
    assert [(one["first"], one["second"]) for one in questions[:5]] != STRIPS, "the sides are ours"
    for one in questions:
        assert one["longer"] == longer_part(one["first"], one["second"])
        assert str(one["first"]) in one["statement"]


def test_a_lesson_in_french_is_read_in_french(
    browser: TestClient, family: str, leo: str, migrated: str
) -> None:
    ask(browser, family, leo, "fr")
    work(migrated)
    lesson = last(browser, family, leo)["lesson"]
    french = {fact.text for fact in WrittenFacts().of("fr")}
    assert french.issuperset(lesson["explanations"][0]["rests_on"])
    asked = lesson["example"]
    question = Question("strips", asked["first"], asked["second"])
    assert asked["statement"] == WrittenQuestions().of(question, "fr")


def test_the_child_does_nothing_of_it_before_it_is_accepted(
    browser: TestClient, provider: FakeProvider, family: str, leo: str, migrated: str
) -> None:
    draft = written(browser, family, leo, migrated)
    enter(browser, family, leo)
    assert start(browser)["presentation"] is None
    for refused in (
        last(browser, family, leo),
        ask(browser, family, leo),
        decide(browser, family, leo, draft["id"], "accepted"),
    ):
        assert refused == (403, "adult_only")
    assert rows(migrated, "SELECT decision FROM content.lesson_drafts") == [None]


def test_an_accepted_lesson_is_the_next_one_on_the_page_and_through_an_assistant(
    browser: TestClient, provider: FakeProvider, family: str, leo: str, migrated: str
) -> None:
    draft = written(browser, family, leo, migrated)
    accepted = decide(browser, family, leo, draft["id"], "accepted")
    assert accepted == draft | {"decision": "accepted"}
    assert browser.put(f"{family}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    enter(browser, family, leo)
    at = start(browser)
    assert at["presentation"]["objective"] == draft["lesson"]["objective"]
    assert at["presentation"]["by_ai"] is False, "the invented provider wrote it"
    first = draft["lesson"]["parts"][0][0]
    assert at["question"]["statement"] == first["statement"]
    told = call(assistant(migrated, provider), provider.assistant_token(), "lesson_get", {"locale": "en"})
    assert told["session"] == at
    while question := at["question"]:
        at = answer(browser, at, longer_part(question["first"], question["second"]))
    assert (at["state"], now(browser)) == ("done", at)
    as_adult(browser, provider)
    [record] = read(browser, family, leo)
    assert record["state"] == "done"
    assert (record["answers"][0]["first"], record["answers"][0]["second"]) == (
        first["first"],
        first["second"],
    )


def test_a_lesson_taken_back_stops_and_its_answers_stay(
    browser: TestClient, provider: FakeProvider, family: str, leo: str, migrated: str
) -> None:
    draft = written(browser, family, leo, migrated)
    decide(browser, family, leo, draft["id"], "accepted")
    enter(browser, family, leo)
    at = answer(browser, start(browser), "unsure")
    as_adult(browser, provider)
    assert decide(browser, family, leo, draft["id"], "refused")["decision"] == "refused"
    enter(browser, family, leo)
    assert now(browser) is None
    assert answer(browser, at, "first")["code"] == "question_changed"
    assert by_page(browser, "hint_request", ask_help(at))["code"] == "question_changed"
    after = start(browser)
    assert (after["turn"], after["presentation"]) == (1, None)
    as_adult(browser, provider)
    new, old = read(browser, family, leo)
    assert (new["state"], new["answers"]) == ("asking", [])
    assert [one["answer"] for one in old["answers"]] == ["unsure"]


def test_both_read_that_the_accepted_lesson_is_used_today(
    browser: TestClient, provider: FakeProvider, family: str, leo: str, migrated: str
) -> None:
    mia = add(browser, family, "Mia")

    def today(child: str) -> tuple[Any, ...]:
        found = told(browser.get(f"{family}/{child}/today"))
        return found["lesson"], found["because"], found["waiting"]

    draft = written(browser, family, leo, migrated)
    assert today(leo) == ("strips", "usual", False), "not before a decision"
    decide(browser, family, leo, draft["id"], "accepted")
    assert today(leo) == ("accepted", "accepted", False)
    assert today(mia) == ("strips", "usual", False)
    enter(browser, family, leo)
    start(browser)
    assert by_page(browser, "today_get", {}) == {"lesson": "accepted", "waiting": True, "again_on": None}
    as_adult(browser, provider)
    assert today(leo) == ("accepted", "accepted", True)
    decide(browser, family, leo, draft["id"], "refused")
    assert today(leo) == ("strips", "usual", False), "the open one can no longer go on"


def test_a_refusal_is_final_and_another_lesson_can_be_asked(
    browser: TestClient, family: str, leo: str, migrated: str
) -> None:
    draft = written(browser, family, leo, migrated)
    assert ask(browser, family, leo) == draft, "one at a time"
    days = []
    for _ in range(2):
        assert decide(browser, family, leo, draft["id"], "refused")["decision"] == "refused"
        days += rows(migrated, "SELECT decided_at FROM content.lesson_drafts")
    assert days[0] == days[1], "said twice, it is the same decision"
    assert decide(browser, family, leo, draft["id"], "accepted") == (409, "draft_changed")
    other = ask(browser, family, leo, "fr")
    assert (other["id"] != draft["id"], other["state"], other["language"]) == (True, "queued", "fr")
    assert decide(browser, family, leo, other["id"], "accepted") == (409, "draft_changed"), "not written yet"
    work(migrated)
    assert decide(browser, family, leo, draft["id"], "accepted") == (409, "draft_changed"), "a late click"
    for _ in range(2):
        assert decide(browser, family, leo, other["id"], "accepted")["decision"] == "accepted"
    assert ask(browser, family, leo)["id"] == other["id"]


def test_nobody_else_decides_or_reads(
    browser: TestClient, provider: FakeProvider, family: str, leo: str, migrated: str
) -> None:
    draft = written(browser, family, leo, migrated)
    mia = add(browser, family, "Mia")
    assert last(browser, family, mia) == (404, "no_draft")
    assert decide(browser, family, mia, draft["id"], "accepted") == (409, "draft_changed")
    assert decide(browser, family, leo, str(uuid4()), "accepted") == (409, "draft_changed")
    assert decide(browser, family, leo, draft["id"], "perhaps") == (422, "invalid_request")
    assert ask(browser, family, leo, "de") == (422, "invalid_request")
    address = f"{family}/{leo}/lesson-draft"
    more = browser.post(address, json={"language": "en", "pace": "accelerate"}, headers=SAME_ORIGIN)
    assert told(more) == (422, "invalid_request"), "the brief says the pace"
    said = {"decision": "accepted", "lesson": {}}
    more = browser.put(f"{address}/{draft['id']}/decision", json=said, headers=SAME_ORIGIN)
    assert told(more) == (422, "invalid_request"), "nobody corrects a lesson by this way"
    as_adult(browser, provider, "subject-2")
    open_family(browser)
    assert last(browser, family, leo) == (404, "no_such_profile")
    assert decide(browser, family, leo, draft["id"], "accepted") == (404, "no_such_profile")
    assert rows(migrated, "SELECT decision FROM content.lesson_drafts") == [None]


def test_a_brother_or_a_sister_keeps_the_written_lesson(
    browser: TestClient, family: str, leo: str, migrated: str
) -> None:
    draft = written(browser, family, leo, migrated)
    decide(browser, family, leo, draft["id"], "accepted")
    enter(browser, family, add(browser, family, "Mia"))
    assert start(browser)["presentation"] is None


def test_a_child_has_one_accepted_lesson_at_most(
    browser: TestClient, family: str, leo: str, migrated: str
) -> None:
    draft = written(browser, family, leo, migrated)
    decide(browser, family, leo, draft["id"], "accepted")
    again = """
        INSERT INTO content.lesson_drafts
            (workspace_id, profile_id, id, language, lesson, model, prompt, decision, decided_at)
        SELECT workspace_id, profile_id, uuidv7(), language, lesson, model, prompt, decision, decided_at
        FROM content.lesson_drafts RETURNING id
    """
    with pytest.raises(DBAPIError, match="one_accepted_lesson"):
        rows(migrated, again)


@pytest.mark.parametrize(("decision", "seen"), [(None, 0), ("refused", 0), ("accepted", 1)])
def test_the_database_shows_a_child_their_accepted_lesson_only(
    browser: TestClient, family: str, leo: str, migrated: str, decision: str | None, seen: int
) -> None:
    """With the role of the API and no code in between."""
    draft = written(browser, family, leo, migrated)
    mia = add(browser, family, "Mia")
    if decision:
        decide(browser, family, leo, draft["id"], decision)
    [person], [space] = (
        rows(migrated, f"SELECT {one} FROM iam.memberships") for one in ("user_id", "workspace_id")
    )
    for child, expected in ((leo, seen), (mia, 0)):
        with connect("learniverse_app", migrated).begin() as api:
            api.execute(ACT_AS, {"who": str(person), "where": str(space), "child": child})
            count = text("SELECT count(*) FROM content.lesson_drafts")
            assert api.execute(count).scalar_one() == expected
            change = api.execute(
                text("UPDATE content.lesson_drafts SET decision = 'refused', decided_at = now()")
            )
            assert change.rowcount == 0, "a child decides nothing"


@pytest.mark.parametrize(
    "mistake",
    [
        "decision = 'accepted', decided_at = now()",
        f"decision = 'perhaps', decided_at = now(), {WRITTEN}",
        f"decision = 'accepted', {WRITTEN}",
        f"decided_at = now(), {WRITTEN}",
    ],
)
def test_a_decision_is_about_a_written_lesson_and_has_its_day(
    browser: TestClient, family: str, leo: str, migrated: str, mistake: str
) -> None:
    ask(browser, family, leo)
    with pytest.raises(DBAPIError, match="violates check constraint"):
        rows(migrated, f"UPDATE content.lesson_drafts SET {mistake} RETURNING id")


def test_a_lesson_never_points_to_the_draft_of_a_brother_or_a_sister(
    browser: TestClient, family: str, leo: str, migrated: str
) -> None:
    ask(browser, family, leo)
    add(browser, family, "Mia")
    point = """
        INSERT INTO tutor.sessions (workspace_id, profile_id, lesson, lesson_version, draft_id)
        SELECT workspace_id, id, 'unit_fractions', 1, (SELECT id FROM content.lesson_drafts)
        FROM learn.profiles WHERE alias = :alias RETURNING 1
    """
    with pytest.raises(DBAPIError, match="foreign key"), connect("postgres", migrated).begin() as admin:
        admin.execute(text(point), {"alias": "Mia"})
    with connect("postgres", migrated).begin() as admin:
        assert admin.execute(text(point), {"alias": "Leo"}).scalar_one() == 1
        admin.execute(text("DELETE FROM learn.profiles"))
        assert admin.execute(text("SELECT count(*) FROM tutor.sessions")).scalar_one() == 0
