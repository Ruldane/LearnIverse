"""The process that opens documents, reached over a network where nobody else is. See ADR 0028."""

import asyncio
import logging
from dataclasses import dataclass

import httpx2
from pydantic import TypeAdapter, ValidationError

from learniverse.kernel.errors import Unavailable
from learniverse.modules.ingest.domain.documents import Kind
from learniverse.modules.ingest.domain.readings import CannotRead, Line, Unreadable, sound

# The extractor gives up after 15 minutes. A little more, so that its own answer arrives.
DEADLINE_S = 930.0
MOVE_S = 30.0
MOST_BYTES = 10_000_000
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Read:
    pages: list[list[Line]]


@dataclass(frozen=True)
class NotRead:
    code: Unreadable


READ, NOT_READ = TypeAdapter(Read), TypeAdapter(NotRead)


class HttpExtractor:
    """Asks once: the worker decides to try again. When it leaves, the extractor stops reading."""

    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        deadline_s: float = DEADLINE_S,
    ) -> None:
        self._address = f"{origin}/read"
        self._transport = transport
        self._deadline_s = deadline_s

    async def read(self, kind: Kind, content: bytes) -> list[list[Line]]:
        try:
            async with asyncio.timeout(self._deadline_s):
                status, said = await self._ask(kind, content)
        except TimeoutError:
            raise CannotRead("too_slow") from None
        except httpx2.HTTPError as error:
            raise Unavailable(f"extractor: {type(error).__name__}") from None
        if status not in (200, 422):
            raise Unavailable(f"extractor: status {status}")
        try:
            if status == 422:
                raise CannotRead(NOT_READ.validate_json(said, strict=True, extra="forbid").code)
            pages = READ.validate_json(said, strict=True, extra="forbid").pages
        except ValidationError:
            pages = []
        if not sound(pages):
            # What was wrong can hold words of the page, or words made to be read here.
            log.warning("the extractor did not answer with lines on a page")
            raise CannotRead("unreadable")
        return pages

    async def _ask(self, kind: Kind, content: bytes) -> tuple[int, bytes]:
        """No more than `MOST_BYTES`, whatever is sent."""
        limits = httpx2.Timeout(MOVE_S, read=self._deadline_s)
        said = bytearray()
        async with (
            httpx2.AsyncClient(transport=self._transport, timeout=limits, trust_env=False) as client,
            client.stream(
                "POST",
                self._address,
                content=content,
                headers={"Content-Type": kind, "Accept-Encoding": "identity"},
            ) as answer,
        ):
            if "content-encoding" in answer.headers:
                # Nobody asked for it, and a few bytes could become gigabytes.
                return answer.status_code, b""
            async for piece in answer.aiter_bytes():
                said += piece
                if len(said) > MOST_BYTES:
                    return answer.status_code, b""
            return answer.status_code, bytes(said)
