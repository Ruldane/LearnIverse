"""A search of the web: who can ask, when it leaves, and what stays of it."""

from concurrent.futures import ThreadPoolExecutor, wait

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.kernel.errors import Unavailable
from tests.fakes.engine import FakeEngine
from tests.fakes.fetcher import FakeFetcher
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect
from tests.integration.families import Families
from tests.integration.test_briefs import refusal
from tests.integration.test_imports import give, last, turn, work
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family
from tests.integration.test_readings import admin

QUESTIONS = "/api/v1/web/questions"
CE1 = "compare_unit_fractions.exercises.fr-ce1"
COUNT = "SELECT count(*) FROM content.web_searches"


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


def find(browser: TestClient, web: str, question: str = CE1) -> Response:
    return browser.post(f"{web}/searches", json={"question": question}, headers=SAME_ORIGIN)


def test_an_adult_reads_the_exact_words_before_they_leave(
    browser: TestClient, web: str, engine: FakeEngine
) -> None:
    told = browser.get(QUESTIONS).json()
    [ce1] = [one for one in told["questions"] if one["id"] == CE1]
    assert (told["engine"], ce1["kind"], ce1["language"]) == ("fake", "exercises", "fr")
    assert (ce1["grade"], ce1["jurisdiction"]) == ("CE1", "FR")
    assert engine.asked == []
    turn(browser, web, "searched")
    answer = find(browser, web)
    assert answer.status_code == 200, answer.text
    assert engine.asked == [(ce1["words"], "fr")]
    assert answer.json() == {
        "engine": "fake",
        "words": ce1["words"],
        "candidates": [
            {
                "address": "https://maths.example/parts",
                "title": "Parts of a cake",
                "extract": "Cut it in four.",
            }
        ],
    }


def test_a_door_for_addresses_lets_no_search_leave(
    browser: TestClient, web: str, leo: str, engine: FakeEngine
) -> None:
    for opens in ("closed", "given"):
        turn(browser, web, opens)
        assert refusal(find(browser, web)) == (409, "search_closed"), opens
    told = turn(browser, web, "searched")
    assert [change["opens"] for change in told["changes"]] == ["searched", "given"]
    assert turn(browser, web, "searched") == told, "the same choice is not a change"
    assert find(browser, web).status_code == 200
    assert give(browser, leo).status_code == 202, "addresses still leave"
    told = turn(browser, web, "given")
    assert (told["opens"], told["changes"][0]["opens"]) == ("given", "given"), "taken back alone"
    assert refusal(find(browser, web)) == (409, "search_closed")
    assert len(engine.asked) == 1


def test_an_address_still_comes_when_searches_are_allowed(
    browser: TestClient, migrated: str, web: str, leo: str
) -> None:
    turn(browser, web, "searched")
    give(browser, leo)
    assert work(migrated, FakeFetcher())
    assert last(browser, leo) == ("completed", None)


def test_a_word_that_is_not_ours_leaves_nothing(
    browser: TestClient, migrated: str, web: str, leo: str, engine: FakeEngine
) -> None:
    turn(browser, web, "searched")
    for typed in ("Leo", f"{CE1} Leo", "https://school.example/leo", ""):
        assert refusal(find(browser, web, typed)) == (404, "no_such_question"), typed
    more = browser.post(f"{web}/searches", json={"question": CE1, "words": "Leo"}, headers=SAME_ORIGIN)
    assert refusal(more) == (422, "invalid_request")
    assert engine.asked == []
    assert admin(migrated, COUNT) == [0]


def test_a_child_and_another_family_ask_nothing(
    browser: TestClient, provider: FakeProvider, web: str, leo: str, profiles: str, engine: FakeEngine
) -> None:
    turn(browser, web, "searched")
    enter(browser, profiles, leo.split("/")[-2])
    for answer in (browser.get(QUESTIONS), find(browser, web)):
        assert refusal(answer) == (403, "adult_only")
    browser.cookies.clear()
    for answer in (browser.get(QUESTIONS), find(browser, web)):
        assert refusal(answer) == (401, "not_signed_in")
    sign_in(browser, provider, "somebody-else")
    open_family(browser)
    assert refusal(find(browser, web)) == (404, "no_such_space")
    assert engine.asked == []


def test_twenty_searches_a_day_for_a_family(
    browser: TestClient, migrated: str, web: str, engine: FakeEngine
) -> None:
    turn(browser, web, "searched")
    for _ in range(20):
        assert find(browser, web).status_code == 200
    assert refusal(find(browser, web)) == (409, "too_many_today")
    assert len(engine.asked) == 20
    admin(migrated, "UPDATE content.web_searches SET asked_at = now() - interval '25 hours'")
    assert find(browser, web).status_code == 200
    assert admin(migrated, COUNT) == [1], "what no longer counts is not kept"


def test_an_engine_that_fails_says_so_and_still_counts(
    browser: TestClient, migrated: str, web: str, engine: FakeEngine
) -> None:
    def fails() -> None:
        raise Unavailable("engine")

    turn(browser, web, "searched")
    engine.meanwhile = fails
    assert refusal(find(browser, web)) == (503, "unavailable")
    assert admin(migrated, COUNT) == [1], "it may have been paid"
    engine.meanwhile, engine.brings = (lambda: None), []
    assert find(browser, web).json()["candidates"] == []


def test_two_at_once_are_counted_one_after_the_other(
    browser: TestClient, migrated: str, web: str, engine: FakeEngine
) -> None:
    turn(browser, web, "searched")
    lock = text("SELECT pg_advisory_xact_lock(hashtextextended('content.imports ' || :space, 0))")
    with ThreadPoolExecutor(1) as pool:
        with connect("postgres", migrated).begin() as other:
            # Somebody else of the family is in the middle of it.
            other.execute(lock, {"space": web.split("/")[-2]})
            answer = pool.submit(find, browser, web)
            assert not wait([answer], timeout=0.5).done
            assert engine.asked == []
        assert answer.result().status_code == 200
    admin(migrated, "UPDATE content.web_searches SET asked_at = now() - interval '25 hours'")
    add_19 = """INSERT INTO content.web_searches (workspace_id)
                SELECT id FROM iam.workspaces, generate_series(1, 19)"""
    admin(migrated, add_19)
    with ThreadPoolExecutor(4) as pool:
        states = sorted(one.status_code for one in pool.map(lambda _: find(browser, web), range(4)))
    assert states == [200, 409, 409, 409]
    assert len(engine.asked) == 2


def test_a_family_counts_its_own_and_takes_none_back(migrated: str) -> None:
    both = Families(migrated)
    asks = text("INSERT INTO content.web_searches (workspace_id) VALUES (:space)")
    with both.api(both.ana, both.anas) as api:
        api.execute(asks, {"space": both.anas})
        assert api.execute(text("DELETE FROM content.web_searches")).rowcount == 0
        assert api.execute(text(COUNT)).scalar_one() == 1
    with both.api(both.ben, both.bens) as api:
        assert api.execute(text(COUNT)).scalar_one() == 0
        with pytest.raises(DBAPIError, match="row-level security"):
            api.execute(asks, {"space": both.anas})


def test_searches_are_never_open_behind_a_closed_door(migrated: str) -> None:
    both = Families(migrated)
    wrong = text(
        "INSERT INTO content.web_choices (workspace_id, opens, searches) VALUES (:s, 'closed', true)"
    )
    with both.api(both.ana, both.anas) as api, pytest.raises(DBAPIError, match="check constraint"):
        api.execute(wrong, {"s": both.anas})


def test_the_release_before_closes_searches_when_it_turns_the_door(migrated: str) -> None:
    """It knows two states, and writes without the new column."""
    both = Families(migrated)
    opens = text("SELECT content.web_opens(:s)")
    with both.api(both.ana, both.anas) as api:
        new = "INSERT INTO content.web_choices (workspace_id, opens, searches) VALUES (:s, 'given', true)"
        api.execute(text(new), {"s": both.anas})
        assert api.execute(opens, {"s": both.anas}).scalar_one() == "searched"
        before = "INSERT INTO content.web_choices (workspace_id, opens) VALUES (:s, 'given')"
        api.execute(text(before), {"s": both.anas})
        assert api.execute(opens, {"s": both.anas}).scalar_one() == "given"
    with connect("postgres", migrated).connect() as all_rows:
        assert (
            all_rows.execute(text("SELECT count(DISTINCT opens) FROM content.web_choices")).scalar_one() == 1
        )
