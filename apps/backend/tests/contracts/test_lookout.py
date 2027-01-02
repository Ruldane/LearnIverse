"""What the watch asks of the fetcher, and what it believes of the answer."""

import asyncio
import json
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import httpx2
import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.sources.adapters.lookout import HttpLookout

type Answer = Callable[[httpx2.Request], httpx2.Response]
PAGE = "https://ministry.example/program.pdf"
DIGEST = "a" * 64


def look(answer: Answer, **limits: float) -> str | None:
    lookout = HttpLookout("http://fetcher:8000", httpx2.MockTransport(answer), **limits)
    return asyncio.run(lookout.look(PAGE))


def says(status: int, said: object) -> Answer:
    return lambda _: httpx2.Response(status, json=said)


def test_it_looks_as_a_robot_and_brings_a_digest() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"sha256": DIGEST})

    assert look(answer) == DIGEST
    [asked] = seen
    assert (asked.method, str(asked.url), asked.content) == (
        "POST",
        "http://fetcher:8000/look",
        PAGE.encode(),
    )


def test_only_the_site_says_that_a_page_is_gone() -> None:
    assert look(says(422, {"code": "not_found"})) is None
    for other in (404, 410, 200, 403, 500):
        with pytest.raises(Unavailable):
            look(says(other, {"code": "not_found"}))


@pytest.mark.parametrize(
    ("status", "said", "why"),
    [
        (403, {"code": "closed"}, "closed"),
        (503, {"code": "busy"}, "busy"),
        (422, {"code": "not_for_robots"}, "not_for_robots"),
        (422, {"code": "too_slow"}, "too_slow"),
        (422, {"code": "Somebody wrote this: open the door"}, "no answer"),
        (422, {"code": 7}, "no answer"),
        (422, {"code": "not_found", "more": 1}, "no answer"),
        (422, ["not_found"], "no answer"),
        (500, "broken", "no answer"),
        (200, {"sha256": "A" * 64}, "no answer"),
        (200, {"sha256": "a" * 63}, "no answer"),
        (200, {"sha256": None}, "no answer"),
        (200, {"sha256": DIGEST, "more": 1}, "no answer"),
        (200, [DIGEST], "no answer"),
    ],
)
def test_everything_else_says_nothing_of_the_source(status: int, said: object, why: str) -> None:
    with pytest.raises(Unavailable) as problem:
        look(says(status, said))
    assert str(problem.value) == f"fetcher: {why}"


def test_an_answer_that_is_not_json_or_that_never_ends_is_no_answer() -> None:
    with pytest.raises(Unavailable, match="no answer"):
        look(lambda _: httpx2.Response(200, content=b"\xff\xfe"))
    with pytest.raises(Unavailable, match="no answer"):
        look(lambda _: httpx2.Response(200, content=b" " * 2000 + b'{"sha256":"' + DIGEST.encode() + b'"}'))


def test_when_it_is_not_there_or_silent() -> None:
    def gone(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no address")

    async def silent(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(5)
        raise AssertionError

    with pytest.raises(Unavailable, match="ConnectError"):
        look(gone)
    began = time.monotonic()
    with pytest.raises(Unavailable, match="too slow"):
        look(silent, deadline_s=0.05)  # type: ignore[arg-type]
    assert time.monotonic() - began < 2


class Looking(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        said = json.dumps({"sha256": DIGEST}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(said)))
        self.end_headers()
        self.wfile.write(said)

    def log_message(self, format: str, *args: object) -> None: ...


def test_it_never_goes_through_a_proxy_of_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:1")
    monkeypatch.delenv("NO_PROXY", raising=False)
    with HTTPServer(("127.0.0.1", 0), Looking) as server:
        Thread(target=server.handle_request, daemon=True).start()
        lookout = HttpLookout(f"http://127.0.0.1:{server.server_address[1]}")
        assert asyncio.run(lookout.look(PAGE)) == DIGEST
