"""The only way to an action: the right first, then the input, and the result checked before it leaves."""

import asyncio
from collections.abc import Mapping
from dataclasses import replace
from typing import Any
from uuid import UUID

import pytest

from learniverse.actions.catalog import Action, Catalog, Contract
from learniverse.actions.dispatcher import ActionRefused, BrokenResult, Caller, Dispatcher, FieldError
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from tests.fakes.actions import ECHO, EchoInput, EchoResult, Trace

LESSON = "019b0000-0000-7000-8000-000000000001"
SOMEBODY = Actor(UUID(int=9))
READER = Caller(SOMEBODY, frozenset({"profile:read"}), "http")


def call(
    raw: Mapping[str, object], caller: Caller = READER, name: str = "echo", action: Action[Any, Any] = ECHO
) -> Contract:
    return asyncio.run(Dispatcher(Catalog([action]), Trace()).invoke(caller, name, raw))


def refusal(raw: Mapping[str, object], caller: Caller = READER, name: str = "echo") -> ActionRefused:
    with pytest.raises(ActionRefused) as refused:
        call(raw, caller, name)
    return refused.value


def test_a_request_as_it_travels_in_json_reaches_the_action() -> None:
    assert call({"lesson": LESSON}) == EchoResult(lesson=UUID(LESSON), minutes=5)


def test_an_unknown_action_is_refused() -> None:
    assert refusal({}, name="shell").code == "unknown_action"


@pytest.mark.parametrize("scopes", [frozenset(), frozenset({"profile:write"})], ids=["none", "another"])
def test_the_right_is_checked_before_the_input_is_read(scopes: Any) -> None:
    refused = refusal({"lesson": "wrong"}, Caller(SOMEBODY, scopes, "http"))
    assert (refused.code, refused.field_errors) == ("missing_scope", ())


@pytest.mark.parametrize(
    ("raw", "error"),
    [
        ({}, FieldError("lesson", "missing")),
        ({"lesson": "wrong"}, FieldError("lesson", "uuid_parsing")),
        ({"lesson": LESSON, "minutes": "5"}, FieldError("minutes", "int_type")),
        ({"lesson": LESSON, "private words": 1}, FieldError("", "extra_forbidden")),
        ({"lesson": LESSON, "actor_id": LESSON}, FieldError("", "extra_forbidden")),
    ],
    ids=str,
)
def test_a_wrong_input_is_explained_without_repeating_it(raw: dict[str, object], error: FieldError) -> None:
    refused = refusal(raw)
    assert (refused.code, refused.field_errors) == ("invalid_input", (error,))
    assert "private" not in f"{refused!r} {refused} {refused.__cause__!r}"
    assert refused.__suppress_context__


@pytest.mark.parametrize("value", [object(), float("nan")], ids=["object", "nan"])
def test_what_json_cannot_say_is_refused(value: object) -> None:
    refused = refusal({"lesson": value})
    assert (refused.code, refused.field_errors) == ("invalid_input", ())


class Leaking(EchoResult):
    answer_key: str = "42"


@pytest.mark.parametrize(
    "result",
    [
        Leaking(lesson=UUID(LESSON), minutes=5),
        EchoResult.model_construct(lesson=UUID(LESSON)),
        EchoResult.model_construct(lesson=UUID(LESSON), minutes="42"),
        EchoInput(lesson=UUID(LESSON)).model_dump(),
    ],
    ids=["one field more", "one field less", "wrong type", "not a contract"],
)
def test_a_result_that_breaks_the_contract_never_leaves(result: Any) -> None:
    async def broken(_: Actor, __: EchoInput) -> EchoResult:
        return result  # type: ignore[no-any-return]

    with pytest.raises(BrokenResult) as error:
        call({"lesson": LESSON}, action=replace(ECHO, handler=broken))
    assert "42" not in f"{error.value!r} {error.value.__cause__!r}"
    assert error.value.__context__ is None or error.value.__suppress_context__


def test_a_stopped_dependency_is_not_a_refusal() -> None:
    async def stopped(_: Actor, __: EchoInput) -> EchoResult:
        raise Unavailable("database")

    with pytest.raises(Unavailable):
        call({"lesson": LESSON}, action=replace(ECHO, handler=stopped))


def test_a_caller_sees_the_actions_that_all_their_rights_open() -> None:
    both: Any = frozenset({"profile:read", "profile:write"})
    catalog = Catalog([replace(ECHO, name="write", required_scopes=both), ECHO])

    def seen(*scopes: str) -> list[str]:
        caller = Caller(None, frozenset(scopes), "mcp")
        return [action.name for action in Dispatcher(catalog, Trace()).visible(caller)]

    assert seen() == seen("profile:write") == seen("profile") == []
    assert seen("profile:read") == ["echo"]
    assert seen("profile:write", "profile:read") == ["echo", "write"]


def traced(raw: Mapping[str, object], caller: Caller, name: str, trace: Trace) -> str:
    with pytest.raises(ActionRefused) as refused:
        asyncio.run(Dispatcher(Catalog([ECHO]), trace).invoke(caller, name, raw))
    return refused.value.code


def test_each_refusal_leaves_a_trace_without_what_was_sent() -> None:
    trace = Trace()
    nobody, weak = Caller(None, READER.scopes, "mcp"), Caller(SOMEBODY, frozenset(), "mcp")
    traced({}, READER, "private words", trace)
    traced({"lesson": LESSON}, weak, "echo", trace)
    traced({"lesson": "private words"}, READER, "echo", trace)
    traced({"lesson": LESSON}, nobody, "echo", trace)
    assert trace.kept == [
        (SOMEBODY, "http", None, "unknown_action"),
        (SOMEBODY, "mcp", "echo", "missing_scope"),
        (SOMEBODY, "http", "echo", "invalid_input"),
        (None, "mcp", "echo", "no_active_profile"),
    ]


def test_a_refusal_of_the_action_itself_leaves_a_trace_and_an_answer_none() -> None:
    async def refuse(_: Actor, __: EchoInput) -> EchoResult:
        raise ActionRefused("too_late")

    trace = Trace()
    late = Dispatcher(Catalog([replace(ECHO, handler=refuse)]), trace)
    with pytest.raises(ActionRefused, match="too_late"):
        asyncio.run(late.invoke(READER, "echo", {"lesson": LESSON}))
    asyncio.run(Dispatcher(Catalog([ECHO]), trace).invoke(READER, "echo", {"lesson": LESSON}))
    assert trace.kept == [(SOMEBODY, "http", "echo", "too_late")]


def test_a_refusal_is_given_even_when_its_trace_is_lost(caplog: pytest.LogCaptureFixture) -> None:
    lost = Trace(Unavailable("database: a private name"))
    assert traced({}, READER, "private words", lost) == "unknown_action"
    assert "unknown_action" in caplog.text
    assert "private words" not in caplog.text
