"""Profiles through HTTP: an adult adds them and opens one, a child stays inside."""

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.fakes.oidc import PUBLIC, FakeProvider
from tests.fakes.visitor import LOGIN, LOGOUT, ME, SESSION, sign_in, visit
from tests.integration.conftest import connect, url

SAME_ORIGIN = {"Origin": PUBLIC}
COOKIE = "learniverse_session"


def open_family(browser: TestClient) -> str:
    """Return where the profiles of this family are."""
    space = browser.post("/api/v1/workspaces", headers=SAME_ORIGIN).json()["id"]
    return f"/api/v1/workspaces/{space}/profiles"


def add(browser: TestClient, profiles: str, alias: str) -> str:
    answer = browser.post(profiles, json={"alias": alias}, headers=SAME_ORIGIN)
    assert answer.status_code == 201, answer.text
    child: str = answer.json()["id"]
    return child


def enter(browser: TestClient, profiles: str, child: str) -> str:
    return browser.post(f"{profiles}/{child}/enter", headers=SAME_ORIGIN).headers["location"]


@pytest.fixture
def profiles(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def test_an_adult_adds_profiles_and_finds_them_again(
    browser: TestClient, provider: FakeProvider, profiles: str
) -> None:
    assert browser.get(profiles).json() == []
    leo, mia = add(browser, profiles, "  Léo  "), add(browser, profiles, "Mia")
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    sign_in(browser, provider)
    assert browser.get(profiles).json() == [{"id": leo, "alias": "Léo"}, {"id": mia, "alias": "Mia"}]
    me = browser.get(ME).json()
    assert (me["acting_as"], me["profile"]) == ("adult", None)


@pytest.mark.parametrize("alias", ["", "   ", "x" * 31, "a\u0000b", "a\nb", "\u202eoeL", "\u200d"])
def test_a_nickname_that_cannot_be_shown_is_refused(browser: TestClient, profiles: str, alias: str) -> None:
    refused = browser.post(profiles, json={"alias": alias}, headers=SAME_ORIGIN)
    assert (refused.status_code, refused.json()["code"]) == (422, "alias_invalid")


@pytest.mark.parametrize("alias", ["李", "محمد", "می‌خواهم", "Zoë-Lou", "👩‍🚀 Ana"])
def test_a_nickname_can_be_written_in_any_language(browser: TestClient, profiles: str, alias: str) -> None:
    add(browser, profiles, alias)
    assert [profile["alias"] for profile in browser.get(profiles).json()] == [alias]


def test_two_children_never_have_the_same_nickname(browser: TestClient, profiles: str) -> None:
    add(browser, profiles, "Zo\u00eb")
    for same in ("ZOË", "Zoe\u0308"):
        refused = browser.post(profiles, json={"alias": same}, headers=SAME_ORIGIN)
        assert (refused.status_code, refused.json()["code"]) == (409, "alias_taken")


def test_a_double_click_adds_one_child(browser: TestClient, profiles: str) -> None:
    with ThreadPoolExecutor(8) as pool:
        clicks = [
            pool.submit(browser.post, profiles, json={"alias": "Leo"}, headers=SAME_ORIGIN) for _ in range(8)
        ]
        statuses = sorted(click.result(timeout=30).status_code for click in clicks)
    assert statuses == [201] + [409] * 7
    assert len(browser.get(profiles).json()) == 1


@pytest.mark.parametrize("body", [{}, {"alias": 3}, {"alias": "x" * 5000}, []])
def test_a_malformed_request_gets_the_common_error_and_no_echo(
    browser: TestClient, profiles: str, body: object
) -> None:
    refused = browser.post(profiles, json=body, headers=SAME_ORIGIN)
    assert (refused.status_code, refused.json()["code"]) == (422, "invalid_request")
    assert "xxx" not in refused.text


def test_another_family_can_neither_read_add_nor_open(
    browser: TestClient, provider: FakeProvider, profiles: str
) -> None:
    leo = add(browser, profiles, "Leo")
    browser.cookies.clear()
    sign_in(browser, provider, "subject-2")
    own = open_family(browser)
    assert browser.get(profiles).json() == []
    refused = browser.post(profiles, json={"alias": "Intruder"}, headers=SAME_ORIGIN)
    assert (refused.status_code, refused.json()["code"]) == (404, "no_such_space")
    for place in (profiles, own):
        assert enter(browser, place, leo) == "/?lang=en&profile=unavailable"
    assert browser.get(ME).json()["acting_as"] == "adult"


def test_a_child_sees_one_profile_and_cannot_act_as_the_adult(browser: TestClient, profiles: str) -> None:
    leo, mia = add(browser, profiles, "Leo"), add(browser, profiles, "Mia")
    opened = browser.post(f"{profiles}/{leo}/enter", params={"lang": "fr"}, headers=SAME_ORIGIN)
    assert (opened.status_code, opened.headers["location"]) == (303, "/?lang=fr")

    me = browser.get(ME).json()
    assert (me["acting_as"], me["profile"], me["workspaces"]) == ("learner", {"id": leo, "alias": "Leo"}, [])
    refusals = [
        browser.get(profiles),
        browser.post(profiles, json={"alias": "Noe"}, headers=SAME_ORIGIN),
        browser.post("/api/v1/workspaces", headers=SAME_ORIGIN),
    ]
    assert [(answer.status_code, answer.json()["code"]) for answer in refusals] == [(403, "adult_only")] * 3
    assert enter(browser, profiles, mia) == "/?lang=en", "a child has nothing to learn from this answer"
    assert browser.get(ME).json()["profile"]["alias"] == "Leo"


def test_the_session_of_the_adult_ends_when_the_profile_opens(browser: TestClient, profiles: str) -> None:
    leo = add(browser, profiles, "Leo")
    adult = browser.cookies[COOKIE]
    enter(browser, profiles, leo)
    child = browser.cookies[COOKIE]
    assert child != adult
    browser.cookies.clear()
    browser.cookies.set(COOKIE, adult)
    assert browser.get(ME).status_code == 401


def test_two_profiles_opened_at_once_leave_one_session(
    browser: TestClient, profiles: str, migrated: str
) -> None:
    children = [add(browser, profiles, name) for name in ("Leo", "Mia")] * 3
    with ThreadPoolExecutor(6) as pool:
        for click in [pool.submit(enter, browser, profiles, child) for child in children]:
            click.result(timeout=30)
    with connect("postgres", migrated).connect() as connection:
        kept = connection.execute(text("SELECT profile_id IS NOT NULL FROM iam.sessions")).scalars().all()
    assert kept == [True]


def test_the_session_of_a_child_lasts_no_longer_than_the_one_it_replaces(
    browser: TestClient, profiles: str, migrated: str
) -> None:
    leo = add(browser, profiles, "Leo")
    query = text("SELECT expires_at FROM iam.sessions")
    with connect("postgres", migrated).connect() as connection:
        before = connection.execute(query).scalar_one()
        enter(browser, profiles, leo)
        assert connection.execute(query).scalar_one() == before


def test_leaving_a_profile_asks_for_the_password_of_the_adult(
    browser: TestClient, provider: FakeProvider, profiles: str
) -> None:
    enter(browser, profiles, add(browser, profiles, "Leo"))
    asked = parse_qs(urlsplit(browser.get(LOGIN).headers["location"]).query)
    assert asked["prompt"] == ["login"]
    assert browser.get(ME).json()["acting_as"] == "learner", "asking is not enough to leave"
    child = browser.cookies[COOKIE]
    sign_in(browser, provider)
    assert browser.get(ME).json()["acting_as"] == "adult"
    browser.cookies.clear()
    browser.cookies.set(COOKIE, child)
    assert browser.get(ME).status_code == 401


def test_a_child_who_removes_the_question_from_the_address_stays_inside(
    browser: TestClient, provider: FakeProvider, profiles: str
) -> None:
    """The sign-in service then answers from its memory, with the time of the last real password."""
    enter(browser, profiles, add(browser, profiles, "Leo"))
    provider.remembers = True
    start = browser.get(LOGIN).headers["location"].replace("prompt=login", "prompt=")
    back = browser.get("/api/v1/auth/callback", params=provider.approve(start))
    assert back.headers["location"] == "/?lang=en&sign_in=failed"
    assert browser.get(ME).json()["acting_as"] == "learner"


def test_a_child_can_sign_out(browser: TestClient, profiles: str) -> None:
    enter(browser, profiles, add(browser, profiles, "Leo"))
    assert "/logout?" in browser.post(LOGOUT, headers=SAME_ORIGIN).headers["location"]
    assert browser.get(SESSION).json() == {"signed_in": False}


def test_a_profile_out_of_reach_does_not_turn_the_child_into_an_adult(
    browser: TestClient, profiles: str, migrated: str
) -> None:
    enter(browser, profiles, add(browser, profiles, "Leo"))
    with connect("postgres", migrated).begin() as connection:
        connection.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    me = browser.get(ME).json()
    assert (me["acting_as"], me["profile"], me["workspaces"]) == ("learner", None, [])


def test_deleting_a_profile_ends_its_session(browser: TestClient, profiles: str, migrated: str) -> None:
    enter(browser, profiles, add(browser, profiles, "Leo"))
    with connect("postgres", migrated).begin() as connection:
        connection.execute(text("DELETE FROM learn.profiles"))
    assert browser.get(ME).status_code == 401


@pytest.mark.parametrize("path", ["", f"/{uuid4()}/enter"])
def test_another_site_neither_adds_nor_opens_a_profile(browser: TestClient, profiles: str, path: str) -> None:
    refused = browser.post(profiles + path, json={"alias": "x"}, headers={"Origin": "https://evil.example"})
    assert (refused.status_code, refused.json()["code"]) == (403, "foreign_origin")


def test_nobody_reaches_a_profile_without_signing_in(browser: TestClient, profiles: str) -> None:
    leo = add(browser, profiles, "Leo")
    browser.cookies.clear()
    assert browser.get(profiles).status_code == 401
    assert browser.post(profiles, json={"alias": "x"}, headers=SAME_ORIGIN).status_code == 401
    assert enter(browser, profiles, leo) == "/?lang=en"
    assert COOKIE not in browser.cookies


def test_when_the_database_is_down_opening_a_profile_brings_back_to_the_page(provider: FakeProvider) -> None:
    with visit(url("learniverse_app").set(port=5999), provider) as client:
        client.cookies.set(COOKIE, "any")
        place = f"/api/v1/workspaces/{uuid4()}/profiles"
        assert enter(client, place, str(uuid4())) == "/?lang=en&profile=unavailable"
