"""What the application asks of the encoder, and what it takes as an answer."""

import asyncio
import gzip
import json
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any

import httpx2
import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.retrieval.adapters.encoder import HttpEncoder
from learniverse.modules.retrieval.public import NUMBERS, Meaning, Meanings, Passage

type Answer = Callable[[httpx2.Request], httpx2.Response]
VECTOR = [0.0625] * NUMBERS


def encoder(answer: Answer, **limits: float) -> HttpEncoder:
    return HttpEncoder("http://encoder:8000", httpx2.MockTransport(answer), **limits)


def says(body: object, status: int = 200) -> Answer:
    content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return lambda _: httpx2.Response(status, content=content)


def question(answer: Answer) -> Meaning:
    return asyncio.run(encoder(answer).question("partager un gâteau"))


def page(answer: Answer, *lines: str) -> Meanings:
    return asyncio.run(encoder(answer).page(lines or ("Un gâteau.", "", "Deux parts.")))


def passage(**over: object) -> dict[str, Any]:
    return {"first": 0, "last": 2, "vector": VECTOR, **over}


def test_it_sends_the_words_and_nothing_about_who_asks() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return says({"space": "s/1", "vector": VECTOR})(request)

    assert question(answer) == Meaning("s/1", VECTOR)
    [request] = seen
    assert (request.method, str(request.url)) == ("POST", "http://encoder:8000/question")
    assert json.loads(request.content) == {"words": "partager un gâteau"}
    assert set(request.headers) <= {
        "host", "accept", "accept-encoding", "connection", "user-agent", "content-type", "content-length",
    }  # fmt: skip


def test_it_sends_the_lines_of_a_page_as_they_are() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return says({"space": "s/1", "passages": [passage()]})(request)

    assert page(answer) == Meanings("s/1", [Passage(0, 2, VECTOR)])
    assert str(seen[0].url) == "http://encoder:8000/page"
    assert json.loads(seen[0].content) == {"lines": ["Un gâteau.", "", "Deux parts."]}


def test_the_largest_page_fits_in_what_the_encoder_takes() -> None:
    """It takes 500,000 bytes. A letter of four bytes stays four bytes."""
    seen: list[int] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(len(request.content))
        return says({"space": "s/1", "passages": []})(request)

    page(answer, *["🍰" * 10] * 5_000)
    assert seen[0] < 500_000


@pytest.mark.parametrize("status", [404, 413, 422, 500, 503])
def test_a_refusal_is_not_an_answer(status: int) -> None:
    """Even when it looks like one."""
    with pytest.raises(Unavailable):
        question(says({"space": "s/1", "vector": VECTOR}, status))
    with pytest.raises(Unavailable):
        page(says({"space": "s/1", "passages": []}, status))


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"<html>",
        {},
        {"space": "s/1"},
        {"space": "", "vector": VECTOR},
        {"space": "s" * 101, "vector": VECTOR},
        {"space": "s/1", "vector": VECTOR[1:]},
        {"space": "s/1", "vector": [*VECTOR, 0.1]},
        {"space": "s/1", "vector": ["0.1"] * NUMBERS},
        {"space": "s/1", "vector": [float("nan")] * NUMBERS},
        {"space": "s/1", "vector": [float("inf")] * NUMBERS},
        {"space": "s/1", "vector": VECTOR, "more": 1},
    ],
)
def test_something_else_is_not_the_meaning_of_a_question(body: object) -> None:
    with pytest.raises(Unavailable):
        question(says(body))


@pytest.mark.parametrize(
    "one",
    [
        passage(first=-1),
        passage(last=3),
        passage(first=2, last=1),
        passage(vector=VECTOR[1:]),
        passage(first="0"),
        {"first": 0, "last": 0},
    ],
)
def test_a_passage_is_inside_its_page(one: object) -> None:
    with pytest.raises(Unavailable):
        page(says({"space": "s/1", "passages": [one]}))


def test_too_many_passages() -> None:
    assert len(page(says({"space": "s/1", "passages": [passage()] * 200})).passages) == 200
    with pytest.raises(Unavailable):
        page(says({"space": "s/1", "passages": [passage()] * 201}))


def test_a_question_does_not_wait_for_long() -> None:
    async def never(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(5)
        raise AssertionError

    slow = HttpEncoder("http://encoder:8000", httpx2.MockTransport(never), question_s=0.05)
    with pytest.raises(Unavailable):
        asyncio.run(asyncio.wait_for(slow.question("a"), 2))


def test_an_answer_is_bounded_and_not_compressed() -> None:
    told = json.dumps({"space": "s/1", "vector": VECTOR}).encode()
    with pytest.raises(Unavailable):
        question(says(told + b" " * 3_000_000))
    squeezed = {"content-encoding": "gzip"}
    with pytest.raises(Unavailable):
        question(lambda _: httpx2.Response(200, content=gzip.compress(told), headers=squeezed))


class Encoding(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"space": "s/1", "vector": VECTOR}).encode())


def test_the_words_never_go_through_a_proxy_of_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """With a real connection: the library looks at the environment only then."""
    with HTTPServer(("127.0.0.1", 0), Encoding) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY"):
            monkeypatch.setenv(name, "http://127.0.0.1:9")
        there = HttpEncoder(f"http://127.0.0.1:{server.server_port}")
        assert asyncio.run(there.question("partager")).space == "s/1"
        server.shutdown()


def test_nobody_answers() -> None:
    def refused(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("a secret of a child")

    with pytest.raises(Unavailable) as broken:
        question(refused)
    assert "secret" not in str(broken.value)
