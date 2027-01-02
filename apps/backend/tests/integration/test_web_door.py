"""The door of a family to the web: who opens it, who reads how it stands, and who knows nothing of it."""

from concurrent.futures import ThreadPoolExecutor, wait
from functools import partial

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect
from tests.integration.test_briefs import refusal
from tests.integration.test_imports import give, turn
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family
from tests.integration.test_readings import admin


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


def test_a_new_family_is_closed_and_an_adult_opens_it(browser: TestClient, web: str) -> None:
    assert browser.get(web).json() == {"opens": "closed", "changes": []}
    told = turn(browser, web, "given")
    assert (told["opens"], [(c["opens"], c["by_me"]) for c in told["changes"]]) == (
        "given",
        [("given", True)],
    )
    assert turn(browser, web, "given") == told, "the same choice is not a change"
    told = turn(browser, web, "closed")
    assert told == browser.get(web).json()
    assert [change["opens"] for change in told["changes"]] == ["closed", "given"], "the newest first"
    assert refusal(browser.put(web, json={"opens": "everything"}, headers=SAME_ORIGIN)) == (
        422,
        "invalid_request",
    )


def test_a_child_and_another_family_reach_nothing(
    browser: TestClient, provider: FakeProvider, web: str, leo: str, profiles: str
) -> None:
    turn(browser, web, "given")
    give(browser, leo)
    child = leo.split("/")[-2]
    enter(browser, profiles, child)
    for answer in (browser.get(web), browser.get(f"{leo}/imports"), give(browser, leo)):
        assert refusal(answer) == (403, "adult_only")
    assert refusal(browser.put(web, json={"opens": "closed"}, headers=SAME_ORIGIN)) == (403, "adult_only")
    browser.cookies.clear()
    sign_in(browser, provider, "somebody-else")
    open_family(browser)
    assert refusal(browser.get(web)) == (404, "no_such_space")
    for opens in ("given", "closed"):
        answer = browser.put(web, json={"opens": opens}, headers=SAME_ORIGIN)
        assert refusal(answer) == (404, "no_such_space")
    for answer in (browser.get(f"{leo}/imports"), give(browser, leo)):
        assert refusal(answer) == (404, "no_such_profile")


def test_the_other_adult_reads_that_somebody_else_chose(
    browser: TestClient, provider: FakeProvider, migrated: str, web: str
) -> None:
    turn(browser, web, "given")
    browser.cookies.clear()
    sign_in(browser, provider, "the-other-one")
    admin(
        migrated,
        """INSERT INTO iam.memberships (workspace_id, user_id, role)
           SELECT (SELECT id FROM iam.workspaces), id, 'guardian'
           FROM iam.users WHERE subject = 'the-other-one'""",
    )
    told = browser.get(web).json()
    assert (told["opens"], told["changes"][0]["by_me"]) == ("given", False)
    assert turn(browser, web, "closed")["changes"][0]["by_me"] is True


def test_two_adults_at_once_come_one_after_the_other(
    browser: TestClient, migrated: str, web: str, leo: str
) -> None:
    """Somebody else of the family is in the middle of it. Nobody reads before they finished."""
    lock = text("SELECT pg_advisory_xact_lock(hashtextextended('content.imports ' || :space, 0))")
    for ask in (partial(turn, browser, web, "given"), partial(give, browser, leo)):
        with ThreadPoolExecutor(1) as pool:
            with connect("postgres", migrated).begin() as other:
                other.execute(lock, {"space": web.split("/")[-2]})
                answer = pool.submit(ask)
                assert not wait([answer], timeout=0.5).done
            answer.result()
    assert len(browser.get(web).json()["changes"]) == len(browser.get(f"{leo}/imports").json()) == 1
