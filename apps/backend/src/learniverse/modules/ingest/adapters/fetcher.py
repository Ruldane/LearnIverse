"""The process that opens an address of the web, reached over a network where nobody else is. See ADR 0057."""

import asyncio
import logging
from dataclasses import dataclass
from typing import Literal

import httpx2
from pydantic import TypeAdapter, ValidationError

from learniverse.kernel.errors import Unavailable
from learniverse.modules.ingest.domain.addresses import CannotOpen, Fetched, Unopened, given_address

# The fetcher gives up after a minute. A little more, so that its own answer arrives.
DEADLINE_S = 75.0
# The largest file, and the line before it.
MOST_BYTES = 50_010_000
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Came:
    """The first line of an answer. The file comes after."""

    address: str
    # The fetcher keeps a web page for itself, and gives its words. See ADR 0059.
    kind: Literal["text/plain", "application/pdf", "image/jpeg", "image/png"]


@dataclass(frozen=True)
class DidNot:
    code: Unopened


CAME, DID_NOT = TypeAdapter(Came), TypeAdapter(DidNot)


class HttpFetcher:
    """Asks once: the worker decides to try again."""

    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        deadline_s: float = DEADLINE_S,
    ) -> None:
        self._address = f"{origin}/open"
        self._transport = transport
        self._deadline_s = deadline_s

    async def open(self, address: str) -> Fetched:
        try:
            async with asyncio.timeout(self._deadline_s):
                status, said = await self._ask(address)
        except TimeoutError:
            raise CannotOpen("too_slow") from None
        except httpx2.HTTPError as error:
            raise Unavailable(f"fetcher: {type(error).__name__}") from None
        if status == 403:
            raise CannotOpen("web_not_set_up")
        if status not in (200, 422):
            raise Unavailable(f"fetcher: status {status}")
        try:
            if status == 422:
                raise CannotOpen(DID_NOT.validate_json(said, extra="forbid").code)
            return _fetched(said)
        except (ValidationError, ValueError):
            # What was wrong can hold the address, or words made to be read here.
            log.warning("the fetcher did not answer with a file")
            raise CannotOpen("unreachable") from None

    async def _ask(self, address: str) -> tuple[int, bytes]:
        """No more than `MOST_BYTES`, whatever is sent."""
        said = bytearray()
        async with (
            httpx2.AsyncClient(
                transport=self._transport, timeout=self._deadline_s, trust_env=False
            ) as client,
            client.stream(
                "POST", self._address, content=address.encode(), headers={"Accept-Encoding": "identity"}
            ) as answer,
        ):
            if "content-encoding" in answer.headers:
                # Nobody asked for it, and a few bytes could become gigabytes.
                return answer.status_code, b""
            async for piece in answer.aiter_bytes():
                said += piece
                if len(said) > MOST_BYTES:
                    raise CannotOpen("too_large")
            return answer.status_code, bytes(said)


def _fetched(said: bytes) -> Fetched:
    """Raise when one thing is not as it should be: who opened the page of a stranger is not believed."""
    first, _, content = said.partition(b"\n")
    came = CAME.validate_json(first, extra="forbid")
    if given_address(came.address) != came.address:
        raise ValueError("not the address of a page")
    return Fetched(came.address, came.kind, content)
