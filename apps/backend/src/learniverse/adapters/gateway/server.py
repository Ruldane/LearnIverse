"""The end of the wire where the provider is. One address, one kind of order, one proof of who asks."""

import asyncio
import logging
from hmac import compare_digest

from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from learniverse.ai.gateway.contracts import Gateway, Order, OrderRefused

MOST_BYTES = 1_000_000
MOST_AT_ONCE = 8
log = logging.getLogger(__name__)


def create_app(gateway: Gateway, proof: str, most_at_once: int = MOST_AT_ONCE) -> Starlette:
    places = asyncio.Semaphore(most_at_once)

    expected = f"Bearer {proof}".encode()

    async def ask(request: Request) -> Response:
        if not compare_digest(request.headers.get("authorization", "").encode(), expected):
            # Nothing is read, and no place is taken: each order is paid for.
            log.warning("who asks did not prove it")
            return _code(401, "who_asks")
        if places.locked():
            # Before anything is read: who asks knows that nothing was sent.
            return _code(503, "busy")
        async with places:
            return await _answer(gateway, request)

    async def health(_: Request) -> Response:
        return JSONResponse({})

    return Starlette(routes=[Route("/ask", ask, methods=["POST"]), Route("/health", health)])


async def _answer(gateway: Gateway, request: Request) -> Response:
    content = bytearray()
    async for piece in request.stream():
        content += piece
        if len(content) > MOST_BYTES:
            return _code(413, "too_large")
    try:
        order = Order.model_validate_json(bytes(content))
    except ValidationError:
        log.warning("%d bytes: not an order", len(content))
        return _code(422, "invalid")
    try:
        answer = await gateway.ask(order)
    except OrderRefused as refused:
        log.warning("%s: %s, request %s", order.purpose, refused.code, order.request_id)
        return _code(422, refused.code)
    return Response(answer.model_dump_json(), media_type="application/json")


def _code(status: int, code: str) -> Response:
    return JSONResponse({"code": code}, status)
