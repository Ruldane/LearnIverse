"""The MCP server alone: what it shows, what it hides, and what it answers when something breaks."""

from dataclasses import replace
from typing import Any
from uuid import UUID

import pytest
from starlette.applications import Starlette

from learniverse.actions.catalog import Action, Catalog
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.public import Refused
from learniverse.transports.mcp.server import create_server
from tests.fakes.actions import CHANGE, ECHO, EchoInput, EchoResult, Receipts, Trace
from tests.fakes.assistant import call, post, talk
from tests.fakes.oidc import ISSUER, PUBLIC

ECHO_CALLABLE = replace(ECHO, name="echo", agent_callable=True)
HIDDEN = replace(ECHO, name="hidden", agent_callable=False)
LESSON = {"lesson": "019b0000-0000-7000-8000-000000000001"}
HOSTS = {"Host": PUBLIC.removeprefix("http://"), "Authorization": "Bearer child"}


async def recognise(token: str) -> tuple[Actor | None, frozenset[str]]:
    if token == "down":
        raise Unavailable("sign-in service: a private address")
    if token == "nobody":
        return None, frozenset({"profile:read"})
    if token == "weak":
        return Actor(UUID(int=1), UUID(int=2), UUID(int=3)), frozenset({"openid"})
    if token != "child":
        raise Refused("a private reason")
    return Actor(UUID(int=1), UUID(int=2), UUID(int=3)), frozenset({"profile:read"})


async def ready() -> bool:
    return True


def server(*actions: Action[Any, Any]) -> Starlette:
    return create_server(Catalog(actions), Trace(), Receipts(), recognise, ready, PUBLIC, ISSUER)


def failing(error: Exception) -> Action[Any, Any]:
    async def handler(_: Actor, __: EchoInput) -> EchoResult:
        raise error

    return replace(ECHO_CALLABLE, handler=handler)


def test_an_action_that_the_tutor_cannot_call_does_not_exist_here() -> None:
    async def names(client: Any) -> list[str]:
        return [tool.name for tool in (await client.list_tools()).tools]

    assert talk(server(HIDDEN, ECHO_CALLABLE), "child", names) == ["echo"]
    assert call(server(HIDDEN, ECHO_CALLABLE), "child", "hidden", LESSON) == {"code": "unknown_action"}


def test_a_tool_without_its_right_is_hidden_and_still_refused() -> None:
    async def listed(client: Any) -> Any:
        return await client.list_tools()

    seen = talk(server(ECHO_CALLABLE), "weak", listed)
    assert (seen.tools, seen.cache_scope, seen.ttl_ms) == ([], "private", 0)
    assert call(server(ECHO_CALLABLE), "weak", "echo", LESSON)["code"] == "missing_scope"


def test_a_tool_that_writes_says_so_and_asks_for_an_identifier() -> None:
    async def listed(client: Any) -> Any:
        return (await client.list_tools()).tools

    writes, reads = talk(server(replace(CHANGE, agent_callable=True), ECHO_CALLABLE), "child", listed)
    assert (reads.annotations.read_only_hint, writes.annotations.read_only_hint) == (True, False)
    assert writes.annotations.idempotent_hint is True
    assert "request_id" in writes.input_schema["required"]


def test_a_token_that_no_child_is_open_to_can_do_nothing() -> None:
    said = call(server(ECHO_CALLABLE), "nobody", "echo", LESSON)
    assert said == {"code": "no_active_profile", "retryable": False, "field_errors": []}


def test_something_that_does_not_answer_can_be_tried_again() -> None:
    said = call(server(failing(Unavailable("database: a private name"))), "child", "echo", LESSON)
    assert said == {"code": "unavailable", "retryable": True, "field_errors": []}


def test_a_defect_says_nothing_about_itself(caplog: pytest.LogCaptureFixture) -> None:
    for error in (RuntimeError("a private detail"), KeyError("a private detail")):
        said = call(server(failing(error)), "child", "echo", LESSON)
        assert said == {"code": "internal_error"}
    # The log names the defect. It never holds a value, which could be the work of a child.
    assert "RuntimeError" in caplog.text
    assert "a private detail" not in caplog.text


def test_a_client_without_a_token_learns_where_to_ask_for_one() -> None:
    refused = post(server(ECHO_CALLABLE), {"Host": HOSTS["Host"]})
    place = f"{PUBLIC}/.well-known/oauth-protected-resource/mcp"
    assert refused.status_code == 401
    assert f'resource_metadata="{place}"' in refused.headers["www-authenticate"]
    assert 'scope="profile:read"' in refused.headers["www-authenticate"]


def test_a_refused_token_is_not_explained() -> None:
    refused = post(server(ECHO_CALLABLE), HOSTS | {"Authorization": "Bearer other"})
    assert refused.status_code == 401
    assert "private" not in refused.text + str(refused.headers)


def test_a_stopped_sign_in_service_is_not_a_refusal() -> None:
    answer = post(server(ECHO_CALLABLE), HOSTS | {"Authorization": "Bearer down"})
    assert (answer.status_code, answer.json()["code"]) == (503, "unavailable")
    assert "private" not in answer.text


def test_another_site_or_another_name_is_refused() -> None:
    assert post(server(ECHO_CALLABLE), HOSTS).status_code == 200
    assert post(server(ECHO_CALLABLE), HOSTS | {"Origin": PUBLIC}).status_code == 200
    assert post(server(ECHO_CALLABLE), HOSTS | {"Origin": "http://elsewhere"}).status_code == 403
    assert post(server(ECHO_CALLABLE), HOSTS | {"Host": "elsewhere"}).status_code == 421
