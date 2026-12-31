"""Opening a family space through HTTP, and finding it again."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.fakes.oidc import PUBLIC, FakeProvider
from tests.fakes.visitor import LOGOUT, ME, sign_in
from tests.integration.conftest import connect

WORKSPACES = "/api/v1/workspaces"
SAME_ORIGIN = {"Origin": PUBLIC}


def count(database: str, table: str) -> int:
    with connect("postgres", database).connect() as connection:
        number: int = connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()
        return number


def test_a_person_opens_a_family_space_and_finds_it_again(
    browser: TestClient, provider: FakeProvider
) -> None:
    sign_in(browser, provider)
    assert browser.get(ME).json()["workspaces"] == []

    opened = browser.post(WORKSPACES, headers=SAME_ORIGIN)
    assert opened.status_code == 200
    space = opened.json()
    assert space.pop("id")
    assert space == {"kind": "family", "role": "guardian"}

    browser.post(LOGOUT, headers=SAME_ORIGIN)
    sign_in(browser, provider)
    assert browser.get(ME).json()["workspaces"] == [opened.json()]


def test_two_people_never_see_the_space_of_the_other(browser: TestClient, provider: FakeProvider) -> None:
    spaces = []
    for subject in ("subject-1", "subject-2"):
        browser.cookies.clear()
        sign_in(browser, provider, subject)
        assert browser.get(ME).json()["workspaces"] == []
        spaces.append(browser.post(WORKSPACES, headers=SAME_ORIGIN).json())
        assert browser.get(ME).json()["workspaces"] == [spaces[-1]]
    assert spaces[0]["id"] != spaces[1]["id"]


def test_asking_many_times_at_once_opens_one_space(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    sign_in(browser, provider)
    with ThreadPoolExecutor(8) as pool:
        requests = [pool.submit(browser.post, WORKSPACES, headers=SAME_ORIGIN) for _ in range(8)]
        answers = [request.result(timeout=30) for request in requests]
    assert {answer.status_code for answer in answers} == {200}
    assert len({answer.json()["id"] for answer in answers}) == 1
    assert (count(migrated, "iam.workspaces"), count(migrated, "iam.memberships")) == (1, 1)


@pytest.mark.parametrize(
    ("signed_in", "origin", "status"), [(False, PUBLIC, 401), (True, "https://evil.example", 403)]
)
def test_a_stranger_or_another_site_opens_nothing(
    browser: TestClient, provider: FakeProvider, migrated: str, signed_in: bool, origin: str, status: int
) -> None:
    if signed_in:
        sign_in(browser, provider)
    assert browser.post(WORKSPACES, headers={"Origin": origin}).status_code == status
    assert count(migrated, "iam.workspaces") == 0


def test_a_person_removed_from_a_space_no_longer_finds_it(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    sign_in(browser, provider)
    browser.post(WORKSPACES, headers=SAME_ORIGIN)
    with connect("postgres", migrated).begin() as connection:
        connection.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert browser.get(ME).json()["workspaces"] == []
    refused = browser.post(WORKSPACES, headers=SAME_ORIGIN)
    assert (refused.status_code, refused.json()["code"]) == (409, "family_left")
