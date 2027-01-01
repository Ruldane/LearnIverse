"""What each provider promises, whoever it is. Against a false network: no key and nothing to pay."""

import asyncio
import logging
import socket
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx2
import pytest
from tests.fakes import answers
from tests.fakes.network import KEY, SECRET, Network
from tests.fakes.provider import order

from learniverse.adapters.providers.anthropic import AnthropicProvider
from learniverse.adapters.providers.openai import OpenAIProvider
from learniverse.ai.gateway.contracts import Order, OrderRefused, Outcome, Provider
from learniverse.modules.lessons.public import LessonDraft


@dataclass(frozen=True)
class Case:
    make: Callable[..., Provider]
    address: str
    answer: Callable[[], object]
    request_id: str
    elsewhere: dict[str, str]
    stops: tuple[str, ...]

    def ask(self, network: Network, asked: Order | None = None) -> Outcome:
        provider = self.make(KEY, "a-model", transport=httpx2.MockTransport(network))
        return asyncio.run(provider.ask(asked or order()))


CASES = {
    "anthropic": Case(
        make=AnthropicProvider,
        address="https://api.anthropic.com/v1/messages",
        answer=answers.anthropic,
        request_id="request-id",
        elsewhere={
            "ANTHROPIC_BASE_URL": "http://elsewhere.test",
            "ANTHROPIC_API_KEY": "another-key",
            "ANTHROPIC_AUTH_TOKEN": "another-token",
        },
        stops=("ANTHROPIC_CUSTOM_HEADERS",),
    ),
    "openai": Case(
        make=OpenAIProvider,
        address="https://api.openai.com/v1/responses",
        answer=answers.openai,
        request_id="x-request-id",
        elsewhere={
            "OPENAI_BASE_URL": "http://elsewhere.test",
            "OPENAI_API_KEY": "another-key",
            "OPENAI_ADMIN_KEY": "another-key",
        },
        stops=("OPENAI_CUSTOM_HEADERS", "OPENAI_ORG_ID", "OPENAI_PROJECT_ID"),
    ),
}


@pytest.fixture(params=CASES)
def name(request: pytest.FixtureRequest) -> str:
    return str(request.param)


@pytest.fixture
def case(name: str) -> Case:
    return CASES[name]


def test_it_accepts_the_shape_of_a_lesson(case: Case) -> None:
    """What a provider cannot say in a shape is refused before anything is sent."""
    network = Network(case.answer())
    assert case.ask(network, order(answer_schema=LessonDraft.model_json_schema())).state == "ok"


def test_it_says_its_name_and_its_model(name: str, case: Case) -> None:
    provider = case.make(KEY, "a-model")
    assert (provider.name, provider.model) == (name, "a-model")


def test_it_goes_to_one_address_with_the_key_in_one_header(case: Case) -> None:
    network = Network(case.answer())
    assert case.ask(network).state == "ok"
    (request,) = network.received
    assert str(request.url) == case.address
    assert [name for name, value in request.headers.items() if KEY in value] == ["authorization"]
    assert KEY.encode() not in request.content


def test_an_order_without_material_says_so(case: Case) -> None:
    network = Network(case.answer())
    case.ask(network)
    assert b"There is no material." in network.received[0].content


def test_the_environment_changes_nothing(case: Case, monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in case.elsewhere.items():
        monkeypatch.setenv(name, value)
    network = Network(case.answer())
    case.ask(network)
    (request,) = network.received
    assert str(request.url) == case.address
    assert request.headers["authorization"] == f"Bearer {KEY}"


def test_what_the_library_takes_without_asking_stops_the_process(
    case: Case, monkeypatch: pytest.MonkeyPatch
) -> None:
    for variable in case.stops:
        with monkeypatch.context() as only, pytest.raises(SystemExit, match=variable):
            only.setenv(variable, "X-Child: Zelie")
            case.make(KEY, "a-model")


def test_a_proxy_of_the_environment_receives_nothing(case: Case, monkeypatch: pytest.MonkeyPatch) -> None:
    """No name is found here, so nothing can leave this computer. The false proxy has an address."""
    find, met = socket.getaddrinfo, []

    def only_here(host: str, *rest: Any, **more: Any) -> Any:
        if host != "127.0.0.1":
            raise socket.gaierror("no name")
        return find(host, *rest, **more)

    async def meet(_: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        met.append("somebody")
        writer.close()

    async def asked() -> Outcome:
        async with await asyncio.start_server(meet, "127.0.0.1", 0) as proxy:
            port = proxy.sockets[0].getsockname()[1]
            monkeypatch.setenv("HTTPS_PROXY", f"http://127.0.0.1:{port}")
            return await case.make(KEY, "a-model").ask(order())

    monkeypatch.setattr(socket, "getaddrinfo", only_here)
    outcome = asyncio.run(asked())
    assert (met, outcome.model_dump()) == ([], {"state": "unavailable", "reason": "provider_down"})


def test_only_the_time_to_reach_somebody_is_counted_here(case: Case) -> None:
    network = Network(case.answer())
    case.ask(network)
    (request,) = network.received
    assert request.extensions["timeout"] == {"connect": 5.0, "read": None, "write": None, "pool": None}


@pytest.mark.parametrize("error", [httpx2.ConnectError, httpx2.ConnectTimeout])
def test_nobody_reached_is_not_paid(case: Case, error: type[httpx2.TransportError]) -> None:
    network = Network(None, breaks=lambda request: error("no", request=request))
    assert case.ask(network).model_dump() == {"state": "unavailable", "reason": "provider_down"}
    assert len(network.received) == 1


@pytest.mark.parametrize("error", [httpx2.ReadTimeout, httpx2.ReadError, httpx2.RemoteProtocolError])
def test_a_silence_after_the_request_may_have_been_paid(
    case: Case, error: type[httpx2.TransportError]
) -> None:
    network = Network(None, breaks=lambda request: error("no", request=request))
    with pytest.raises(Exception):  # noqa: B017
        case.ask(network)
    assert len(network.received) == 1


@pytest.mark.parametrize("status", [307, 408, 409, 418, 500, 502, 503, 504])
def test_another_error_may_have_been_paid_and_is_not_tried_again(case: Case, status: int) -> None:
    again = {"x-should-retry": "true", "retry-after": "0", "location": "https://elsewhere.test/"}
    network = Network({"error": {"type": "api_error", "message": "No."}}, status, again)
    with pytest.raises(Exception):  # noqa: B017
        case.ask(network)
    assert [str(request.url) for request in network.received] == [case.address]


def test_a_shape_that_cannot_be_written_is_refused_before_anything_is_sent(case: Case) -> None:
    network = Network(case.answer())
    with pytest.raises(OrderRefused) as refused:
        case.ask(network, order(answer_schema={"type": "object", "properties": {"reply": {}}}))
    assert (refused.value.code, network.received) == ("shape_not_supported", [])


def test_a_log_has_the_cause_and_no_word(name: str, case: Case, caplog: pytest.LogCaptureFixture) -> None:
    logging.getLogger(name).setLevel(logging.DEBUG)
    body = {"type": "error", "error": {"type": "invalid_request_error", "message": f"About {SECRET}"}}
    with caplog.at_level(logging.DEBUG):
        case.ask(Network(body, 400, {case.request_id: "req_9"}), order(instructions=SECRET))
    assert f"{name}: 400 invalid_request_error" in caplog.text
    assert "req_9" in caplog.text
    assert [one.name for one in caplog.records if one.name.startswith(f"{name}.")] == []
    assert SECRET not in caplog.text
    assert KEY not in caplog.text
