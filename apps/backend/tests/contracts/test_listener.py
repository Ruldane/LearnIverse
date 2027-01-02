"""What the application asks of the process that listens, and what it takes as an answer."""

import asyncio
import logging
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import httpx2
import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.media.adapters.listener import HttpListener

type Answer = Callable[[httpx2.Request], httpx2.Response]
SOUND = b"\x01\x02" * 50


def heard_by(answer: Answer) -> str:
    listener = HttpListener("http://listener:8000", httpx2.MockTransport(answer))
    return asyncio.run(listener.hear(SOUND, "fr", 3, 6))


def gives(content: bytes, status: int = 200) -> Answer:
    return lambda _: httpx2.Response(status, content=content)


def test_it_sends_the_sound_the_pieces_and_nothing_about_who_speaks() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return gives(b'{"heard": "second"}')(request)

    assert heard_by(answer) == "second"
    [request] = seen
    assert request.method == "POST"
    assert str(request.url) == "http://listener:8000/answer?language=fr&first=3&second=6"
    assert request.content == SOUND
    assert set(request.headers) <= {
        "host", "accept", "accept-encoding", "connection", "user-agent", "content-type", "content-length",
    }  # fmt: skip


@pytest.mark.parametrize("heard", ["first", "second", "unsure", "nothing"])
def test_the_four_answers(heard: str) -> None:
    assert heard_by(gives(f'{{"heard": "{heard}"}}'.encode())) == heard


@pytest.mark.parametrize("status", [404, 413, 422, 500, 503])
def test_a_refusal_is_not_an_answer(status: int) -> None:
    """Even when it looks like one."""
    with pytest.raises(Unavailable, match=f"status {status}"):
        heard_by(gives(b'{"heard": "first"}', status))


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"first",
        b"[]",
        b"{}",
        b'{"heard": null}',
        b'{"heard": "a secret of a child"}',
        b'{"heard": ["first"]}',
        b'{"heard": "first", "words": "a secret of a child"}',
        b"[" * 100_000,
        b'{"heard": "first"}' + b" " * 2_000,
    ],
)
def test_something_else_is_not_an_answer(content: bytes) -> None:
    with pytest.raises(Unavailable, match="not an answer"):
        heard_by(gives(content))


def test_a_child_does_not_wait_for_long() -> None:
    async def never(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(5)
        raise AssertionError

    slow = HttpListener("http://listener:8000", httpx2.MockTransport(never), deadline_s=0.05)
    with pytest.raises(Unavailable, match="TimeoutError"):
        asyncio.run(asyncio.wait_for(slow.hear(SOUND, "en", 3, 6), 2))


LINES = ("Je ne sais pas.", "Lequel est le plus facile\xa0?", "Merci.")


def line_heard_by(answer: Answer) -> str:
    listener = HttpListener("http://listener:8000", httpx2.MockTransport(answer))
    return asyncio.run(listener.hear_line(SOUND, "fr", LINES))


def test_it_sends_the_three_lines_and_nothing_about_who_speaks() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return gives(b'{"heard": "third"}')(request)

    assert line_heard_by(answer) == "third"
    [request] = seen
    assert (request.method, request.url.path) == ("POST", "/line")
    assert request.url.params.multi_items() == [("language", "fr"), *(("line", line) for line in LINES)]
    assert request.content == SOUND


@pytest.mark.parametrize("heard", ["first", "second", "third", "nothing"])
def test_the_lines_that_can_be_heard(heard: str) -> None:
    assert line_heard_by(gives(f'{{"heard": "{heard}"}}'.encode())) == heard


def test_an_answer_is_not_a_line_nor_a_line_an_answer() -> None:
    with pytest.raises(Unavailable, match="not an answer"):
        line_heard_by(gives(b'{"heard": "unsure"}'))
    with pytest.raises(Unavailable, match="not an answer"):
        heard_by(gives(b'{"heard": "third"}'))
    with pytest.raises(Unavailable, match="status 422"):
        line_heard_by(gives(b'{"heard": "first"}', 422))


class Listening(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"heard": "first"}')


def test_the_sound_never_goes_through_a_proxy_of_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """With a real connection: the library looks at the environment only then."""
    with HTTPServer(("127.0.0.1", 0), Listening) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY"):
            monkeypatch.setenv(name, "http://127.0.0.1:9")
        there = HttpListener(f"http://127.0.0.1:{server.server_port}")
        assert asyncio.run(there.hear(SOUND, "en", 3, 6)) == "first"
        server.shutdown()


def test_nobody_answers_and_nothing_of_it_is_written(caplog: pytest.LogCaptureFixture) -> None:
    def refused(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("a secret of a child")

    with caplog.at_level(logging.DEBUG), pytest.raises(Unavailable, match="ConnectError") as broken:
        heard_by(refused)
    assert "secret" not in str(broken.value) + caplog.text
