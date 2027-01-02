"""What the application asks of the process that speaks, and what it takes as an answer."""

import asyncio
import gzip
import json
import logging
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import httpx2
import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.media.adapters.speaker import MOST_BYTES, HttpSpeaker

type Answer = Callable[[httpx2.Request], httpx2.Response]
SOUND = b"RIFF\x10\x00\x00\x00WAVEfmt and the rest"


def said_by(answer: Answer, text: str = "Un tiers.") -> bytes:
    speaker = HttpSpeaker("http://speaker:8000", httpx2.MockTransport(answer))
    return asyncio.run(speaker.say(text, "fr"))


def gives(content: bytes, status: int = 200, headers: dict[str, str] | None = None) -> Answer:
    return lambda _: httpx2.Response(status, content=content, headers=headers)


def test_it_sends_the_words_their_language_and_nothing_about_who_asks() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return gives(SOUND)(request)

    assert said_by(answer) == SOUND
    [request] = seen
    assert (request.method, str(request.url)) == ("POST", "http://speaker:8000/speech")
    assert json.loads(request.content) == {"text": "Un tiers.", "language": "fr"}
    assert set(request.headers) <= {
        "host", "accept", "accept-encoding", "connection", "user-agent", "content-type", "content-length",
    }  # fmt: skip


@pytest.mark.parametrize("status", [404, 413, 422, 500, 503])
def test_a_refusal_is_not_a_sound(status: int) -> None:
    """Even when it looks like one."""
    with pytest.raises(Unavailable, match=f"^speaker: status {status}$"):
        said_by(gives(SOUND, status))


@pytest.mark.parametrize("content", [b"", b"<html>", b"RIFF\x10\x00\x00\x00AVI ", b"{}"])
def test_something_else_is_not_a_sound(content: bytes) -> None:
    with pytest.raises(Unavailable):
        said_by(gives(content))


def test_an_answer_is_bounded_and_not_compressed() -> None:
    full = SOUND + b" " * (MOST_BYTES - len(SOUND))
    assert len(said_by(gives(full))) == MOST_BYTES
    with pytest.raises(Unavailable):
        said_by(gives(full + b" "))
    with pytest.raises(Unavailable):
        said_by(gives(gzip.compress(SOUND), headers={"content-encoding": "gzip"}))


def test_a_child_does_not_wait_for_long() -> None:
    async def never(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(5)
        raise AssertionError

    slow = HttpSpeaker("http://speaker:8000", httpx2.MockTransport(never), deadline_s=0.05)
    with pytest.raises(Unavailable):
        asyncio.run(asyncio.wait_for(slow.say("a", "en"), 2))


class Speaking(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(SOUND)


def test_the_words_never_go_through_a_proxy_of_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """With a real connection: the library looks at the environment only then."""
    with HTTPServer(("127.0.0.1", 0), Speaking) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY"):
            monkeypatch.setenv(name, "http://127.0.0.1:9")
        there = HttpSpeaker(f"http://127.0.0.1:{server.server_port}")
        assert asyncio.run(there.say("one", "en")) == SOUND
        server.shutdown()


def test_nobody_answers_and_no_word_is_written(caplog: pytest.LogCaptureFixture) -> None:
    def refused(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("a secret of a child")

    with caplog.at_level(logging.DEBUG), pytest.raises(Unavailable) as broken:
        said_by(refused, "a secret of a child")
    assert "secret" not in str(broken.value) + caplog.text
