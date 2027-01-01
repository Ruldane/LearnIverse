"""What the worker asks of the extractor, and what it believes of the answer: as little as of a stranger."""

import asyncio
import gzip
import json
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx2
import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.ingest.adapters.extractor import HttpExtractor
from learniverse.modules.ingest.public import CannotRead, Line, Opened

type Answer = Callable[[httpx2.Request], httpx2.Response]
LINE: dict[str, Any] = {
    "text": "Léa partage un gâteau.",
    "left": 0.1,
    "top": 0.2,
    "width": 0.5,
    "height": 0.03,
    "how": "recognised",
    "score": 91,
}


def ask(answer: Answer, **limits: float) -> Opened:
    async def once() -> Opened:
        extractor = HttpExtractor("http://extractor:8000", httpx2.MockTransport(answer), **limits)
        return await extractor.read("image/png", b"\x89PNG")

    return asyncio.run(once())


def told(pages: object, *pictures: bytes, sizes: object = None) -> bytes:
    """One line, then the pictures. Without a picture, each page says 0."""
    none = [0] * len(pages) if isinstance(pages, list) else []
    sizes = sizes if sizes is not None else [len(picture) for picture in pictures] or none
    return json.dumps({"pages": pages, "pictures": sizes}).encode() + b"\n" + b"".join(pictures)


def says(pages: object, *pictures: bytes, sizes: object = None) -> Answer:
    return lambda _: httpx2.Response(200, content=told(pages, *pictures, sizes=sizes))


def test_it_sends_the_file_and_nothing_about_the_child() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return says([[LINE], []])(request)

    assert ask(answer) == Opened([[Line(**LINE)], []], [None, None])
    [request] = seen
    assert (request.method, str(request.url)) == ("POST", "http://extractor:8000/read")
    assert request.content == b"\x89PNG"
    assert set(request.headers) <= {
        "host", "accept", "accept-encoding", "connection", "user-agent", "content-type", "content-length",
    }  # fmt: skip


class Endless(httpx2.AsyncByteStream):
    """It stops by itself after 100 MB, so that a missing limit fails and does not fill the memory."""

    sent = 0

    async def __aiter__(self) -> AsyncIterator[bytes]:
        while self.sent < 100:
            self.sent += 1
            yield b" " * 1_000_000


def test_an_answer_without_end_is_not_received() -> None:
    endless = Endless()
    with pytest.raises(CannotRead):
        ask(lambda _: httpx2.Response(200, stream=endless))
    assert endless.sent == 61


def test_an_answer_that_grows_once_opened_is_refused() -> None:
    small = gzip.compress(told([[LINE]]))
    with pytest.raises(CannotRead):
        ask(lambda _: httpx2.Response(200, content=small, headers={"content-encoding": "gzip"}))


@pytest.mark.parametrize("code", ["locked", "too_many_pages", "too_slow", "unreadable"])
def test_a_document_that_cannot_be_read_says_why(code: str) -> None:
    with pytest.raises(CannotRead) as refusal:
        ask(lambda _: httpx2.Response(422, json={"code": code}))
    assert refusal.value.code == code


@pytest.mark.parametrize(
    "answer",
    [
        httpx2.Response(503, json={"code": "busy"}),
        httpx2.Response(500),
        httpx2.Response(302, headers={"location": "http://elsewhere/"}),
    ],
    ids=["busy", "broken", "elsewhere"],
)
def test_what_may_pass_is_tried_again(answer: httpx2.Response) -> None:
    with pytest.raises(Unavailable):
        ask(lambda _: answer)


def test_a_stopped_extractor_is_tried_again() -> None:
    def stopped(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused")

    with pytest.raises(Unavailable):
        ask(stopped)


def test_an_extractor_that_never_answers_ends_the_reading() -> None:
    """It gives up by itself before that. Waiting a second time would take as long."""

    class Slow(httpx2.AsyncByteStream):
        async def __aiter__(self) -> AsyncIterator[bytes]:
            while True:
                await asyncio.sleep(0.02)
                yield b" "

    with pytest.raises(CannotRead) as refusal:
        ask(lambda _: httpx2.Response(200, stream=Slow()), deadline_s=0.2)
    assert refusal.value.code == "too_slow"


@pytest.mark.parametrize(
    "change",
    [
        {"text": ""},
        {"text": "a\x00b"},
        {"text": "two\nlines"},
        {"text": "x" * 5001},
        {"left": -0.1},
        {"top": -0.1},
        {"width": -0.1},
        {"height": -0.1},
        {"left": 0.9},
        {"top": 0.99},
        {"width": 1.2},
        {"how": "guessed"},
        {"score": 101},
        {"score": -1},
        {"score": None},
        {"how": "written"},
        {"more": "words"},
        {"left": "0.1"},
    ],
    ids=str,
)
def test_an_answer_that_is_not_lines_on_a_page_is_refused(change: dict[str, object]) -> None:
    with pytest.raises(CannotRead) as refusal:
        ask(says([[{**LINE, **change}]]))
    assert refusal.value.code == "unreadable"


@pytest.mark.parametrize(
    "answer",
    [
        says([]),
        says([[]] * 151),
        says([[LINE] * 5001]),
        says("text"),
        lambda _: httpx2.Response(200, content=b"<html>"),
        lambda _: httpx2.Response(200, content=told([[LINE]])[:-1] + b" " * 10_000_000 + b"\n"),
        lambda _: httpx2.Response(200, content=b'{"pages": [[{"text": NaN}]], "pictures": [0]}\n'),
        lambda _: httpx2.Response(422, json={"code": "Leo Martin"}),
        lambda _: httpx2.Response(422, content=b"no"),
    ],
    ids=["none", "pages", "lines", "text", "html", "large", "nan", "sentence", "no code"],
)
def test_an_answer_out_of_measure_is_refused(answer: Answer) -> None:
    with pytest.raises(CannotRead) as refusal:
        ask(answer)
    assert refusal.value.code == "unreadable"
