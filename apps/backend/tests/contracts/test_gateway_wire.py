"""Both ends of the wire between who asks and the gateway."""

import asyncio
import gzip
import json
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any

import httpx2
import pytest
from starlette.applications import Starlette

from learniverse.adapters.gateway.client import HttpGateway
from learniverse.adapters.gateway.server import MOST_BYTES, create_app
from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.gateway.contracts import Answer, Order, OrderRefused, Unavailable, Unknown
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper
from tests.fakes.provider import REQUEST, FakeProvider, order

type Said = Callable[[httpx2.Request], httpx2.Response]
PROOF = "a-false-proof-of-who-asks-for-tests"
GOOD_OUTCOME = {"state": "ok", "text": "{}", "usage": {"input_tokens": 1, "output_tokens": 1}}
GOOD = {
    "request_id": str(REQUEST),
    "provider": "fake",
    "model": "fake/1",
    "outcome": GOOD_OUTCOME,
}


def wired(app: Starlette) -> httpx2.ASGITransport:
    """An error of the server stays in the server, as on a real network."""
    return httpx2.ASGITransport(app, raise_app_exceptions=False)


def across(provider: FakeProvider | FixtureProvider, asked: Order | None = None) -> Answer:
    """Through the real server."""
    wire = wired(create_app(Doorkeeper(provider, PURPOSES), PROOF))
    return asyncio.run(HttpGateway("http://gateway:8000", PROOF, wire).ask(asked or order()))


def told(said: Said, seconds: float = 5) -> Answer:
    return asyncio.run(
        HttpGateway("http://gateway:8000", PROOF, httpx2.MockTransport(said), seconds).ask(order())
    )


def says(body: object, status: int = 200, encoding: str = "identity") -> Said:
    content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return lambda _: httpx2.Response(
        status, content=content, headers={"content-encoding": encoding} if encoding != "identity" else {}
    )


def raises(error: Exception) -> Said:
    def said(_: httpx2.Request) -> httpx2.Response:
        raise error

    return said


def post(
    content: bytes, proof: str | None = f"Bearer {PROOF}", provider: FakeProvider | None = None
) -> httpx2.Response:
    provider = provider or FakeProvider()
    headers = {b"authorization": proof.encode()} if proof is not None else {}

    async def send() -> httpx2.Response:
        wire = wired(create_app(Doorkeeper(provider, PURPOSES), PROOF))
        async with httpx2.AsyncClient(transport=wire, base_url="http://gateway:8000") as client:
            return await client.post("/ask", content=content, headers=headers)

    return asyncio.run(send())


def test_an_order_crosses_the_wire_unchanged() -> None:
    provider, asked = FakeProvider(), order(material=[{"handle": "ev_1", "text": "Un gâteau « rond »."}])
    answer = across(provider, asked)
    assert provider.received == [asked]
    assert (answer.request_id, answer.provider, answer.outcome.state) == (REQUEST, "fake", "ok")


def test_the_invented_provider_says_that_it_is_invented() -> None:
    answer = across(FixtureProvider())
    assert (answer.provider, answer.model) == ("fixture", "fixture/1")
    assert answer.outcome.model_dump() == {
        "state": "ok",
        "text": '{"reply": "ready"}',
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def test_the_invented_provider_does_not_invent_what_it_was_not_given() -> None:
    provider = FixtureProvider({})
    assert asyncio.run(provider.ask(order())) == Unavailable(reason="no_fixture")


@pytest.mark.parametrize("code", ["unknown_purpose", "too_many_tokens"])
def test_a_refused_order_is_a_defect_of_who_asks(code: str) -> None:
    asked = {
        "unknown_purpose": order(purpose="unheard_of"),
        "too_many_tokens": order(most_output_tokens=9999),
    }
    with pytest.raises(OrderRefused) as refused:
        across(FakeProvider(), asked[code])
    assert refused.value.code == code


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"{",
        b"[]",
        b'{"purpose": "probe"}',
        b"[" * 50_000,
        order().model_dump_json().encode()[:-1] + b',"model":"big"}',
    ],
)
def test_what_is_not_an_order_is_refused_without_repeating_it(content: bytes) -> None:
    answer = post(content)
    assert (answer.status_code, answer.json()) == (422, {"code": "invalid"})


@pytest.mark.parametrize(
    "proof",
    [
        None,
        "",
        PROOF,
        "Bearer",
        "Bearer ",
        f"Basic {PROOF}",
        f"Bearer {PROOF}x",
        f"Bearer {PROOF[:-1]}",
        f"Bearer {PROOF.upper()}",
        "Bearer é",
    ],
)
def test_an_order_without_the_proof_is_not_even_read(proof: str | None) -> None:
    provider = FakeProvider()
    for content in (order().model_dump_json().encode(), b" " * (MOST_BYTES + 1)):
        answer = post(content, proof, provider)
        assert (answer.status_code, answer.json()) == (401, {"code": "who_asks"})
    assert provider.received == []


def test_who_does_not_prove_takes_no_place() -> None:
    async def both() -> None:
        wire = wired(create_app(Doorkeeper(FakeProvider(seconds=0.1), PURPOSES), PROOF, most_at_once=1))
        known, stranger = (HttpGateway("http://gateway:8000", one, wire) for one in (PROOF, PROOF + "x"))
        first = asyncio.create_task(known.ask(order()))
        await asyncio.sleep(0.03)
        assert (await stranger.ask(order())).outcome == Unavailable(reason="not_allowed"), "and not busy"
        assert (await first).outcome.state == "ok"

    asyncio.run(both())


def test_a_wrong_proof_is_told_as_nothing_done() -> None:
    answer = told(says({"code": "who_asks"}, 401))
    assert (answer.request_id, answer.outcome) == (REQUEST, Unavailable(reason="not_allowed"))
    assert told(says({"code": "other"}, 401)).outcome == Unknown()


def test_the_health_of_the_gateway_needs_no_proof_and_says_nothing() -> None:
    async def health() -> httpx2.Response:
        wire = wired(create_app(Doorkeeper(FakeProvider(), PURPOSES), PROOF))
        async with httpx2.AsyncClient(transport=wire, base_url="http://gateway:8000") as client:
            return await client.get("/health")

    assert (asyncio.run(health())).json() == {}


def test_an_order_that_is_too_large_is_refused() -> None:
    assert post(b" " * (MOST_BYTES + 1)).status_code == 413
    assert post(b" " * MOST_BYTES).status_code == 422


def test_too_many_at_once_are_told_that_nothing_was_done() -> None:
    async def together() -> list[str]:
        provider = FakeProvider(seconds=0.05)
        wire = wired(create_app(Doorkeeper(provider, PURPOSES), PROOF, most_at_once=2))
        gateway = HttpGateway("http://gateway:8000", PROOF, wire)
        answers = await asyncio.gather(*(gateway.ask(order()) for _ in range(3)))
        answers.append(await gateway.ask(order()))
        assert len(provider.received) == 3
        assert Unavailable(reason="busy") in [answer.outcome for answer in answers]
        return [answer.outcome.state for answer in answers]

    states = asyncio.run(together())
    assert sorted(states[:3]) == ["ok", "ok", "unavailable"]
    assert states[3] == "ok", "the places are free again"


def test_a_refusal_gives_its_place_back() -> None:
    async def twice() -> None:
        wire = wired(create_app(Doorkeeper(FakeProvider(), PURPOSES), PROOF, most_at_once=1))
        gateway = HttpGateway("http://gateway:8000", PROOF, wire)
        with pytest.raises(OrderRefused):
            await gateway.ask(order(purpose="unheard_of"))
        assert (await gateway.ask(order())).outcome.state == "ok"

    asyncio.run(twice())


@pytest.mark.parametrize("error", [httpx2.ConnectError("no"), httpx2.ConnectTimeout("no")])
def test_a_gateway_that_nobody_reaches_has_done_nothing(error: Exception) -> None:
    answer = told(raises(error))
    assert (answer.request_id, answer.outcome) == (REQUEST, Unavailable(reason="gateway_down"))


@pytest.mark.parametrize(
    "said",
    [
        raises(httpx2.ReadTimeout("no")),
        raises(httpx2.WriteError("no")),
        raises(httpx2.RemoteProtocolError("no")),
        says({}, 500),
        says(GOOD, 502),
        says({"code": "other"}, 503),
        says(b"not json"),
        says({**GOOD, "more": 1}),
        says({**GOOD, "outcome": {"state": "fine"}}),
        says({**GOOD, "request_id": "01a2d000-0000-7000-8000-000000000002"}),
        says(gzip.compress(json.dumps(GOOD).encode()), encoding="gzip"),
        says(json.dumps({**GOOD, "outcome": {**GOOD_OUTCOME, "text": "a" * 3_000_000}}).encode()),
    ],
)
def test_silence_or_nonsense_after_sending_may_have_been_paid(said: Said) -> None:
    answer = told(said)
    assert (answer.request_id, answer.outcome) == (REQUEST, Unknown())


def test_a_good_answer_is_taken() -> None:
    assert told(says(GOOD)).outcome.state == "ok"


def test_an_endless_answer_does_not_hold_who_asks() -> None:
    async def drip() -> Any:
        while True:
            yield b" "
            await asyncio.sleep(0.01)

    assert told(lambda _: httpx2.Response(200, content=drip()), seconds=0.1).outcome == Unknown()


def test_who_asks_waits_longer_than_any_purpose() -> None:
    """Otherwise an answer that was paid for would arrive for nobody."""
    assert HttpGateway("http://gateway:8000", PROOF).seconds > max(one.seconds for one in PURPOSES.values())


class Gateway(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(GOOD).encode())


def test_an_order_never_goes_through_a_proxy_of_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    with HTTPServer(("127.0.0.1", 0), Gateway) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY"):
            monkeypatch.setenv(name, "http://127.0.0.1:9")
        there = HttpGateway(f"http://127.0.0.1:{server.server_port}", PROOF)
        assert asyncio.run(there.ask(order())).outcome.state == "ok"
        server.shutdown()
