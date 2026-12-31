"""What the API asks of the renderer, and what it does when the renderer fails."""

import asyncio
import json
from collections.abc import Callable

import httpx2
import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.exports.adapters.renderer import MAX_BYTES, HttpRenderer

type Answer = Callable[[httpx2.Request], httpx2.Response]


def ask(answer: Answer) -> bytes:
    async def once() -> bytes:
        renderer = HttpRenderer("http://renderer:8000", httpx2.MockTransport(answer))
        return await renderer.pdf("worksheet", "fr", "a4", {"title": "Une fiche"})

    return asyncio.run(once())


def test_sends_the_document_and_no_address() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, content=b"%PDF-1.4 sheet")

    assert ask(answer) == b"%PDF-1.4 sheet"
    [request] = seen
    assert (request.method, str(request.url)) == ("POST", "http://renderer:8000/pdf")
    assert json.loads(request.content) == {
        "page": "worksheet",
        "locale": "fr",
        "paper": "a4",
        "document": {"title": "Une fiche"},
    }
    assert "cookie" not in request.headers


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(503),
        httpx2.Response(500, content=b"%PDF-1.4 a page of error"),
        httpx2.Response(302, headers={"location": "http://elsewhere/"}),
        httpx2.Response(200, content=b"<!doctype html>"),
        httpx2.Response(200, content=b""),
        httpx2.Response(200, content=b"%PDF-" + b"0" * MAX_BYTES),
    ],
    ids=["busy", "broken", "elsewhere", "not a pdf", "empty", "too large"],
)
def test_gives_nothing_that_is_not_a_whole_pdf(response: httpx2.Response) -> None:
    calls: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        calls.append(str(request.url))
        return response

    with pytest.raises(Unavailable):
        ask(answer)
    assert calls == ["http://renderer:8000/pdf"]


def test_a_stopped_renderer_is_unavailable() -> None:
    def answer(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused")

    with pytest.raises(Unavailable):
        ask(answer)


def test_does_not_wait_for_a_renderer_that_never_ends() -> None:
    async def drops() -> None:
        async def slowly(_: httpx2.Request) -> httpx2.Response:
            await asyncio.sleep(30)
            return httpx2.Response(200, content=b"%PDF-1.4")

        renderer = HttpRenderer("http://renderer:8000", httpx2.MockTransport(slowly), 0.05)
        with pytest.raises(Unavailable):
            await renderer.pdf("worksheet", "en", "a4", {})

    asyncio.run(asyncio.wait_for(drops(), 5))
