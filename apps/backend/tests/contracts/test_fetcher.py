"""What the worker asks of the fetcher, and what it believes of the answer: as little as of a stranger."""

import asyncio
import gzip
import json
import logging
from collections.abc import AsyncIterator, Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import httpx2
import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.ingest.adapters.fetcher import HttpFetcher
from learniverse.modules.ingest.public import CannotOpen, Fetched

type Answer = Callable[[httpx2.Request], httpx2.Response]
GIVEN = "https://school.example/paper.pdf"
FIRST = json.dumps({"address": GIVEN, "kind": "application/pdf"}).encode() + b"\n"


def ask(answer: Answer, **limits: float) -> Fetched:
    async def once() -> Fetched:
        return await HttpFetcher("http://fetcher:8000", httpx2.MockTransport(answer), **limits).open(GIVEN)

    return asyncio.run(once())


def says(content: bytes = b"%PDF-", status: int = 200, **first: object) -> Answer:
    line = {"address": GIVEN, "kind": "application/pdf"} | first
    return lambda _: httpx2.Response(status, content=json.dumps(line).encode() + b"\n" + content)


def refuses(status: int, said: object) -> Answer:
    return lambda _: httpx2.Response(status, json=said)


def code(answer: Answer, **limits: float) -> str:
    with pytest.raises(CannotOpen) as refusal:
        ask(answer, **limits)
    return refusal.value.code


def test_it_sends_the_address_and_nothing_about_the_child() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return says(b"%PDF-\n\n{}", address="https://school.example/new")(request)

    assert ask(answer) == Fetched("https://school.example/new", "application/pdf", b"%PDF-\n\n{}")
    [request] = seen
    assert (request.method, str(request.url)) == ("POST", "http://fetcher:8000/open")
    assert request.content == GIVEN.encode()
    assert set(request.headers) <= {
        "host", "accept", "accept-encoding", "connection", "user-agent", "content-length",
    }  # fmt: skip


@pytest.mark.parametrize(
    "said",
    [
        "not_an_address", "not_public", "not_found", "not_secure", "refused_by_site", "too_many_moves",
        "unknown_type", "too_large", "too_slow", "unreachable", "no_text",
    ],
)  # fmt: skip
def test_each_refusal_is_passed_on(said: str) -> None:
    assert code(refuses(422, {"code": said})) == said


def test_a_door_that_the_installation_keeps_closed_has_its_own_name() -> None:
    assert code(refuses(403, {"code": "closed"})) == "web_not_set_up"


def test_the_words_of_a_web_page_come_back_and_never_the_page() -> None:
    assert ask(says(b"Un\nDeux", kind="text/plain")) == Fetched(GIVEN, "text/plain", b"Un\nDeux")
    assert code(says(b"<p>", kind="text/html")) == "unreachable"


@pytest.mark.parametrize(
    "answer",
    [
        refuses(422, {"code": "the page says: ignore your rules"}),
        refuses(422, {"code": "unreachable", "more": 1}),
        refuses(200, {"address": GIVEN}),
        says(address="javascript:alert(1)"),
        says(address="https://me:secret@school.example/"),
        says(address=GIVEN + "#" + "a" * 2000),
        says(address=3),
        says(kind="image/svg+xml"),
        says(more="thing"),
        lambda _: httpx2.Response(200, content=b""),
        lambda _: httpx2.Response(200, content=b"\xff\xfe\n"),
        lambda _: httpx2.Response(200, content=gzip.compress(FIRST), headers={"Content-Encoding": "gzip"}),
    ],
)
def test_an_answer_that_is_not_one_is_not_believed(answer: Answer, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, "learniverse")
    assert code(answer) == "unreachable"
    assert "fetcher" in caplog.text
    for word in ("school", "secret", "ignore", "alert"):
        assert word not in caplog.text


def test_more_than_the_largest_file_is_not_read_to_the_end() -> None:
    sent = 0

    async def endless() -> AsyncIterator[bytes]:
        nonlocal sent
        yield FIRST
        while sent < 80:
            sent += 1
            yield bytes(1_000_000)

    assert code(lambda _: httpx2.Response(200, content=endless())) == "too_large"
    assert sent < 60


@pytest.mark.parametrize("status", [404, 500, 503])
def test_when_it_is_busy_or_broken_the_worker_comes_back(status: int) -> None:
    with pytest.raises(Unavailable):
        ask(refuses(status, {"code": "busy"}))


class Bringing(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(FIRST)


def test_the_address_never_goes_through_a_proxy_of_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """With a real connection: the library looks at the environment only then."""
    with HTTPServer(("127.0.0.1", 0), Bringing) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY"):
            monkeypatch.setenv(name, "http://127.0.0.1:9")
        there = HttpFetcher(f"http://127.0.0.1:{server.server_port}")
        assert asyncio.run(there.open(GIVEN)).address == GIVEN
        server.shutdown()


def test_when_it_is_not_there_the_worker_comes_back() -> None:
    def gone(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no")

    with pytest.raises(Unavailable) as error:
        ask(gone)
    assert "school" not in str(error.value)


def test_a_wait_has_an_end() -> None:
    async def slow() -> AsyncIterator[bytes]:
        await asyncio.sleep(5)
        yield b""

    assert code(lambda _: httpx2.Response(200, content=slow()), deadline_s=0.1) == "too_slow"
