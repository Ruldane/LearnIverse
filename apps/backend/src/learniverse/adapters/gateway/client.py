"""The end of the wire where somebody asks. In doubt, an order was received."""

import asyncio
from uuid import UUID

import httpx2
from pydantic import ValidationError

from learniverse.ai.gateway.contracts import Answer, Exact, Name, Order, OrderRefused, Unavailable, Unknown

# More than the longest purpose: an answer that is paid for must find somebody.
SECONDS = 150.0
MOST_BYTES = 2_000_000


class Code(Exact):
    code: Name


class HttpGateway:
    def __init__(
        self,
        origin: str,
        proof: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        seconds: float = SECONDS,
    ) -> None:
        self._origin, self._proof, self._transport, self.seconds = origin, proof, transport, seconds

    async def ask(self, order: Order) -> Answer:
        """Once. Raise `OrderRefused`."""
        try:
            async with asyncio.timeout(self.seconds):
                status, said = await self._send(order)
        except (httpx2.ConnectError, httpx2.ConnectTimeout):
            return _nobody(order.request_id, Unavailable(reason="gateway_down"))
        except (TimeoutError, httpx2.HTTPError):
            return _nobody(order.request_id, Unknown())
        try:
            if status != 200:
                return _not_done(order.request_id, status, Code.model_validate_json(said).code)
            answer = Answer.model_validate_json(said)
        except ValidationError:
            return _nobody(order.request_id, Unknown())
        return answer if answer.request_id == order.request_id else _nobody(order.request_id, Unknown())

    async def _send(self, order: Order) -> tuple[int, bytes]:
        """No more than `MOST_BYTES`, whatever is sent."""
        said = bytearray()
        headers = {
            "Accept-Encoding": "identity",
            "Authorization": f"Bearer {self._proof}",
            "Content-Type": "application/json",
        }
        async with (
            httpx2.AsyncClient(transport=self._transport, timeout=self.seconds, trust_env=False) as client,
            client.stream(
                "POST", f"{self._origin}/ask", content=order.model_dump_json(), headers=headers
            ) as answer,
        ):
            if "content-encoding" in answer.headers:
                return answer.status_code, b""
            async for piece in answer.aiter_bytes():
                said += piece
                if len(said) > MOST_BYTES:
                    return answer.status_code, b""
            return answer.status_code, bytes(said)


def _not_done(request_id: UUID, status: int, code: str) -> Answer:
    if status in (413, 422):
        raise OrderRefused(code)
    if (status, code) == (503, "busy"):
        return _nobody(request_id, Unavailable(reason="busy"))
    if (status, code) == (401, "who_asks"):
        return _nobody(request_id, Unavailable(reason="not_allowed"))
    return _nobody(request_id, Unknown())


def _nobody(request_id: UUID, outcome: Unavailable | Unknown) -> Answer:
    """No provider is known to have answered."""
    return Answer(request_id=request_id, provider="none", model="none", outcome=outcome)
