"""Signing in through HTTP, on a real database, with a sign-in service that can lie or stop."""

import pytest
from fastapi.testclient import TestClient
from joserfc.jwk import RSAKey
from sqlalchemy import text

from tests.fakes.oidc import CLIENT_ID, PUBLIC, FakeProvider
from tests.fakes.visitor import CALLBACK, LOGIN, LOGOUT, ME, SESSION, sign_in, visit
from tests.integration.conftest import connect, url


def test_a_person_signs_in_and_keeps_the_same_identity_next_time(
    browser: TestClient, provider: FakeProvider
) -> None:
    assert sign_in(browser, provider) == "/?lang=en"
    assert browser.get(SESSION).json() == {"signed_in": True}
    first = browser.get(ME).json()
    browser.cookies.clear()
    sign_in(browser, provider)
    assert browser.get(ME).json() == first
    browser.cookies.clear()
    sign_in(browser, provider, "subject-2")
    assert browser.get(ME).json() != first


def test_the_language_survives_the_round_trip(browser: TestClient, provider: FakeProvider) -> None:
    start = browser.get(LOGIN, params={"lang": "fr"}).headers["location"]
    assert "ui_locales=fr" in start
    assert browser.get(CALLBACK, params=provider.approve(start)).headers["location"] == "/?lang=fr"


def test_an_unknown_language_is_never_sent_back(browser: TestClient, provider: FakeProvider) -> None:
    start = browser.get(LOGIN, params={"lang": "//evil.example"}).headers["location"]
    assert browser.get(CALLBACK, params=provider.approve(start)).headers["location"] == "/?lang=en"


def test_only_an_opaque_identifier_is_asked_for(browser: TestClient) -> None:
    assert "scope=openid&" in f"{browser.get(LOGIN).headers['location']}&"


@pytest.mark.parametrize(
    "lie",
    [
        {"iss": "http://127.0.0.1:8080/identity/realms/other"},
        {"aud": "another-client"},
        {"aud": [CLIENT_ID, "another-client"]},
        {"azp": "another-client"},
        {"nonce": "another-nonce"},
        {"nonce": None},
        {"exp": 1},
        {"exp": None},
        {"sub": None},
        {"sub": ""},
        {"auth_time": 1},
        {"auth_time": None},
        {"auth_time": "now"},
    ],
    ids=str,
)
def test_a_wrong_token_opens_no_session(
    browser: TestClient, provider: FakeProvider, lie: dict[str, object]
) -> None:
    provider.claims = lie
    assert sign_in(browser, provider) == "/?lang=en&sign_in=failed"
    assert browser.get(ME).status_code == 401


def test_a_token_signed_by_someone_else_opens_no_session(browser: TestClient, provider: FakeProvider) -> None:
    provider.signing_key = RSAKey.generate_key(2048, {"kid": "one"})
    assert sign_in(browser, provider) == "/?lang=en&sign_in=failed"
    assert browser.get(ME).status_code == 401


def test_another_issuer_in_the_discovery_is_refused(browser: TestClient, provider: FakeProvider) -> None:
    provider.issuer = "http://evil.example"
    assert browser.get(LOGIN).headers["location"] == "/?lang=en&sign_in=unavailable"


@pytest.mark.parametrize(
    "change", [{"state": "other"}, {"state": ""}, {"code": "other"}, {"code": ""}], ids=str
)
def test_a_changed_answer_is_refused(
    browser: TestClient, provider: FakeProvider, change: dict[str, str]
) -> None:
    answer = provider.approve(browser.get(LOGIN).headers["location"]) | change
    assert browser.get(CALLBACK, params=answer).headers["location"] == "/?lang=en&sign_in=failed"
    assert browser.get(ME).status_code == 401


def test_the_answer_of_an_attacker_does_not_sign_a_victim_in(
    browser: TestClient, provider: FakeProvider
) -> None:
    stolen = provider.approve(browser.get(LOGIN).headers["location"], "attacker")
    browser.cookies.clear()
    assert browser.get(CALLBACK, params=stolen).headers["location"] == "/?lang=en&sign_in=failed"
    browser.get(LOGIN)
    assert browser.get(CALLBACK, params=stolen).headers["location"] == "/?lang=en&sign_in=failed"
    assert browser.get(ME).status_code == 401


def test_an_answer_works_once(browser: TestClient, provider: FakeProvider) -> None:
    answer = provider.approve(browser.get(LOGIN).headers["location"])
    attempt = dict(browser.cookies)
    browser.get(CALLBACK, params=answer)
    browser.cookies.clear()
    for name, value in attempt.items():
        browser.cookies.set(name, value)
    assert browser.get(CALLBACK, params=answer).headers["location"] == "/?lang=en&sign_in=failed"


def test_a_disabled_account_cannot_sign_in_again(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    sign_in(browser, provider)
    with connect("learniverse_owner", migrated).begin() as connection:
        connection.execute(text("UPDATE iam.users SET status = 'disabled'"))
    browser.cookies.clear()
    assert sign_in(browser, provider) == "/?lang=en&sign_in=failed"


def test_when_the_provider_is_down_sessions_last_and_the_page_can_explain(
    browser: TestClient, provider: FakeProvider
) -> None:
    sign_in(browser, provider)
    provider.down = True
    assert browser.get(ME).status_code == 200
    assert browser.get(LOGIN).headers["location"] == "/?lang=en&sign_in=unavailable"
    left = browser.post(LOGOUT, headers={"Origin": PUBLIC}).headers["location"]
    assert left == "/?lang=en&sign_in=sign_out_incomplete"
    assert browser.get(ME).status_code == 401


def test_the_api_role_cannot_enable_an_account_or_delete_one(migrated: str) -> None:
    query = "SELECT has_table_privilege('iam.users', :right)"
    with connect("learniverse_app", migrated).connect() as connection:
        rights = {
            right: connection.execute(text(query), {"right": right}).scalar_one()
            for right in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE")
        }
    assert [right for right, granted in rights.items() if granted] == ["SELECT", "INSERT"]


def test_another_name_of_this_computer_is_sent_to_the_public_address(browser: TestClient) -> None:
    """Without this, the cookie of the attempt would stay behind on `localhost`."""
    answer = browser.get(LOGIN, params={"lang": "fr"}, headers={"Host": "localhost:8080"})
    assert answer.headers["location"] == f"{PUBLIC}{LOGIN}?lang=fr"
    assert "set-cookie" not in answer.headers


def test_when_the_database_is_down_the_answer_is_the_common_error(provider: FakeProvider) -> None:
    with visit(url("learniverse_app").set(port=5999), provider) as client:
        client.cookies.set("learniverse_session", "any")
        refused = client.get(ME)
        client.cookies.clear()
        assert sign_in(client, provider) == "/?lang=en&sign_in=unavailable"
    assert refused.status_code == 503
    assert (refused.json()["code"], refused.json()["retryable"]) == ("unavailable", True)
