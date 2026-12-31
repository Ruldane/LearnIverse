"""The page and an assistant ask the same action, on the same tables. They must be told the same thing."""

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from mcp import Client
from mcp.types import Tool
from sqlalchemy import text
from starlette.applications import Starlette

from learniverse.adapters.oidc.settings import IssuerSettings
from learniverse.entrypoints.mcp import build
from tests.fakes.assistant import call, talk
from tests.fakes.catalog import fake_catalog
from tests.fakes.oidc import INTERNAL, ISSUER, PUBLIC, FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect, url
from tests.integration.test_briefs import CHALLENGE, write
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

SAID = ("code", "retryable", "field_errors")


def assistant(database: str, provider: FakeProvider) -> Starlette:
    issuer = IssuerSettings(PUBLIC, ISSUER, INTERNAL)
    return build(url("learniverse_app", database), issuer, provider.transport)


def by_page(browser: TestClient, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    answer = browser.post(f"/api/v1/actions/{name}", json=arguments, headers=SAME_ORIGIN)
    said: dict[str, Any] = answer.json()
    return said if answer.is_success else {word: said[word] for word in SAID}


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    """Leo is open to assistants, his sister is not."""
    sign_in(browser, provider)
    profiles = open_family(browser)
    leo, _ = add(browser, profiles, "Léo"), add(browser, profiles, "Mia")
    assert browser.put(f"{profiles}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    return f"{profiles}/{leo}"


def give_the_browser_to_leo(browser: TestClient, leo: str) -> None:
    profiles, _, child = leo.rpartition("/")
    assert enter(browser, profiles, child) == "/?lang=en"


def test_both_channels_give_the_same_profile(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    given = call(assistant(migrated, provider), provider.assistant_token(), "profile_get", {})
    give_the_browser_to_leo(browser, family)
    assert by_page(browser, "profile_get", {}) == given == {"alias": "Léo"}


@pytest.mark.parametrize(
    "arguments",
    [
        {"profile_id": "019b0000-0000-7000-8000-000000000001"},
        {"actor_id": "somebody", "workspace_id": 3},
        {"a secret": None},
    ],
)
def test_both_channels_refuse_the_same_input(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str, arguments: dict[str, Any]
) -> None:
    refused = call(assistant(migrated, provider), provider.assistant_token(), "profile_get", arguments)
    give_the_browser_to_leo(browser, family)
    assert by_page(browser, "profile_get", arguments) == refused
    assert refused["code"] == "invalid_input"
    assert refused["field_errors"] == [{"field": "", "problem": "extra_forbidden"}] * len(arguments)


def test_both_channels_refuse_without_a_child(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    assert browser.delete("/api/v1/assistant", headers=SAME_ORIGIN).status_code == 204
    for arguments, code in (({}, "no_active_profile"), ({"wrong": 1}, "invalid_input")):
        refused = call(assistant(migrated, provider), provider.assistant_token(), "profile_get", arguments)
        assert by_page(browser, "profile_get", arguments) == refused
        assert (refused["code"], refused["retryable"]) == (code, False)


def test_both_channels_give_the_same_first_problem(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    name = "first_activity_get"
    assert write(browser, family, CHALLENGE).status_code == 200
    given = {
        locale: call(assistant(migrated, provider), provider.assistant_token(), name, {"locale": locale})
        for locale in ("en", "fr", "de")
    }
    weak = call(assistant(migrated, provider), provider.assistant_token(scope="profile:read"), name, {})
    give_the_browser_to_leo(browser, family)
    assert {locale: by_page(browser, name, {"locale": locale}) for locale in given} == given
    assert (list(given["en"]), given["de"]["code"], weak["code"]) == (
        ["statement"],
        "invalid_input",
        "missing_scope",
    )


def test_both_channels_give_the_same_worksheet(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    name = "worksheet_get"
    token, weak = provider.assistant_token(), provider.assistant_token(scope="practice:use")
    given = {
        locale: call(assistant(migrated, provider), token, name, {"locale": locale})
        for locale in ("en", "fr", "de")
    }
    assert call(assistant(migrated, provider), weak, name, {"locale": "en"})["code"] == "missing_scope"
    give_the_browser_to_leo(browser, family)
    assert {locale: by_page(browser, name, {"locale": locale}) for locale in given} == given
    assert (len(given["en"]["exercises"]), given["de"]["code"]) == (6, "invalid_input")


def test_both_channels_list_the_same_teachers(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    name = "teacher_list"
    give_the_browser_to_leo(browser, family)
    chosen = by_page(browser, "teacher_choose", {"teacher": "lina", "request_id": str(uuid4())})
    assert chosen == {"teacher": "lina"}
    for locale in ("en", "fr", "de"):
        asked = {"locale": locale}
        given = call(assistant(migrated, provider), provider.assistant_token(), name, asked)
        assert by_page(browser, name, asked) == given
        if locale != "de":
            assert [teacher["id"] for teacher in given["teachers"] if teacher["chosen"]] == ["lina"]
    old = provider.assistant_token(scope="lesson:read profile:read")
    assert call(assistant(migrated, provider), old, name, {"locale": "en"})["code"] == "missing_scope"


def test_one_change_sent_on_both_channels_is_made_once(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    name, app = "teacher_choose", assistant(migrated, provider)
    first, second = ({"teacher": teacher, "request_id": str(uuid4())} for teacher in ("pico", "bo"))
    give_the_browser_to_leo(browser, family)
    assert by_page(browser, name, first) == {"teacher": "pico"}
    assert by_page(browser, name, second) == {"teacher": "bo"}
    token = provider.assistant_token()
    assert call(app, token, name, first) == {"teacher": "pico"}
    listed = by_page(browser, "teacher_list", {"locale": "en"})["teachers"]
    assert [teacher["id"] for teacher in listed if teacher["chosen"]] == ["bo"]
    for wrong, code in (
        (first | {"teacher": "lina"}, "request_reused"),
        ({"teacher": "bo"}, "invalid_input"),
        (first | {"teacher": "nobody"}, "invalid_input"),
    ):
        refused = call(assistant(migrated, provider), token, name, wrong)
        assert by_page(browser, name, wrong) == refused
        assert refused["code"] == code
    weak = provider.assistant_token(scope="teacher:read")
    assert call(assistant(migrated, provider), weak, name, first)["code"] == "missing_scope"


def test_both_channels_refuse_an_unknown_action(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    refused = call(assistant(migrated, provider), provider.assistant_token(), "profile_delete", {})
    assert by_page(browser, "profile_delete", {})["code"] == refused["code"] == "unknown_action"


def test_a_deleted_profile_ends_both(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    app, token = assistant(migrated, provider), provider.assistant_token()
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("DELETE FROM learn.profiles WHERE alias = 'Léo'"))
    assert call(app, token, "profile_get", {})["code"] == "no_active_profile"


def test_a_token_without_the_right_is_refused_like_a_session(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    for scope in ("openid", "", None, "profile:write profile:readable"):
        token = provider.assistant_token(scope=scope)
        assert call(assistant(migrated, provider), token, "profile_get", {})["code"] == "missing_scope"


def test_the_tools_are_the_actions_that_the_tutor_can_call_with_these_rights(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    async def all_pages(client: Client) -> list[Tool]:
        page = await client.list_tools()
        tools = page.tools
        while page.next_cursor:
            page = await client.list_tools(cursor=page.next_cursor)
            tools += page.tools
        return tools

    assert talk(assistant(migrated, provider), provider.assistant_token(scope="openid"), all_pages) == []
    tools = talk(assistant(migrated, provider), provider.assistant_token(), all_pages)
    expected = [action.contract() for action in fake_catalog() if action.agent_callable]
    assert expected
    assert [(t.name, t.description, t.input_schema, t.output_schema) for t in tools] == [
        (a["name"], a["summary"], a["input_schema"], a["output_schema"]) for a in expected
    ]
