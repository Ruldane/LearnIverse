"""What a session allows, how it ends, and what the database and the browser hold about it."""

import hashlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.fakes.oidc import ISSUER, PUBLIC, FakeProvider
from tests.fakes.visitor import CALLBACK, LOGIN, LOGOUT, ME, SESSION, sign_in, visit
from tests.integration.conftest import connect, url

SAME_ORIGIN = {"Origin": PUBLIC}


def as_owner(database: str, statement: str) -> None:
    with connect("learniverse_owner", database).begin() as connection:
        connection.execute(text(statement))


def test_nobody_is_signed_in_at_first(browser: TestClient) -> None:
    assert browser.get(SESSION).json() == {"signed_in": False}
    refused = browser.get(ME)
    assert refused.status_code == 401
    body = refused.json()
    assert body.pop("trace_id")
    assert body == {
        "code": "not_signed_in",
        "message_key": "errors.not_signed_in",
        "retryable": False,
        "field_errors": [],
    }


def test_cookies_are_out_of_reach_of_scripts_and_the_database_cannot_replay_them(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    started = browser.get(LOGIN)
    ended = browser.get(CALLBACK, params=provider.approve(started.headers["location"]))
    cookies = started.headers.get_list("set-cookie") + ended.headers.get_list("set-cookie")
    given = [cookie for cookie in cookies if "Max-Age=0" not in cookie]
    assert len(given) == 2
    for cookie in given:
        assert "HttpOnly" in cookie
        assert "samesite=lax" in cookie.lower()
        assert "eyJ" not in cookie, "a token reached the browser"
    value = browser.cookies["learniverse_session"]
    assert len(value) >= 43
    with connect("learniverse_owner", migrated).connect() as connection:
        row = connection.execute(text("SELECT * FROM iam.sessions")).one()
    assert row.token_hash == hashlib.sha256(value.encode()).digest()
    assert value not in str(row)


def test_signing_in_again_replaces_the_session(browser: TestClient, provider: FakeProvider) -> None:
    sign_in(browser, provider)
    old = browser.cookies["learniverse_session"]
    sign_in(browser, provider)
    assert browser.cookies["learniverse_session"] != old
    browser.cookies.clear()
    browser.cookies.set("learniverse_session", old)
    assert browser.get(ME).status_code == 401


@pytest.mark.parametrize(
    "event",
    [
        "UPDATE iam.sessions SET last_seen_at = now() - interval '2 hours'",
        "UPDATE iam.sessions SET expires_at = now()",
        "UPDATE iam.users SET status = 'disabled'",
        "DELETE FROM iam.sessions",
    ],
)
def test_a_session_ends(browser: TestClient, provider: FakeProvider, migrated: str, event: str) -> None:
    sign_in(browser, provider)
    assert browser.get(ME).status_code == 200
    as_owner(migrated, event)
    assert browser.get(ME).status_code == 401
    assert browser.get(SESSION).json() == {"signed_in": False}


def test_use_extends_a_session_but_never_past_twelve_hours(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    sign_in(browser, provider)
    as_owner(migrated, "UPDATE iam.sessions SET last_seen_at = now() - interval '119 minutes'")
    assert browser.get(ME).status_code == 200
    query = "SELECT now() - last_seen_at < interval '1 minute', expires_at - created_at FROM iam.sessions"
    with connect("learniverse_owner", migrated).connect() as connection:
        extended, lifetime = connection.execute(text(query)).one()
    assert extended
    assert lifetime.total_seconds() == 12 * 3600


def test_old_sessions_disappear_at_the_next_sign_in(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    sign_in(browser, provider)
    as_owner(migrated, "UPDATE iam.sessions SET last_seen_at = now() - interval '3 hours'")
    browser.cookies.clear()
    sign_in(browser, provider, "subject-2")
    with connect("learniverse_owner", migrated).connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM iam.sessions")).scalar_one() == 1


@pytest.mark.parametrize(
    "origin", [None, "null", "http://127.0.0.1:9999", "http://localhost:8080", "https://evil.example"]
)
def test_another_site_cannot_sign_a_person_out(
    browser: TestClient, provider: FakeProvider, origin: str | None
) -> None:
    sign_in(browser, provider)
    refused = browser.post(LOGOUT, headers={"Origin": origin} if origin else {})
    assert refused.status_code == 403
    assert refused.json()["code"] == "foreign_origin"
    assert browser.get(ME).status_code == 200


def test_signing_out_ends_the_session_here_and_at_the_provider(
    browser: TestClient, provider: FakeProvider
) -> None:
    sign_in(browser, provider)
    old = browser.cookies["learniverse_session"]
    response = browser.post(LOGOUT, params={"lang": "fr"}, headers=SAME_ORIGIN)
    assert response.status_code == 303
    assert response.headers["location"].startswith(f"{ISSUER}/logout?")
    assert "id_token_hint=eyJ" in response.headers["location"]
    assert "learniverse_session" not in browser.cookies
    browser.cookies.set("learniverse_session", old)
    assert browser.get(ME).status_code == 401


def test_signing_out_twice_is_harmless(browser: TestClient) -> None:
    assert browser.post(LOGOUT, headers=SAME_ORIGIN).headers["location"] == "/?lang=en"


@pytest.mark.parametrize(("address", "secure"), [(PUBLIC, False), ("https://learn.example", True)])
def test_cookies_travel_only_encrypted_as_soon_as_the_site_is(
    migrated: str, provider: FakeProvider, address: str, secure: bool
) -> None:
    with visit(url("learniverse_app", migrated), provider, address) as client:
        started = client.get(LOGIN)
        ended = client.get(CALLBACK, params=provider.approve(started.headers["location"]))
    cookies = started.headers.get_list("set-cookie") + ended.headers.get_list("set-cookie")[:1]
    assert ["Secure" in cookie for cookie in cookies] == [secure, secure]
