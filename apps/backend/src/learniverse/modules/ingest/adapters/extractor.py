"""The process that opens documents, reached over a network where nobody else is. See ADR 0028."""

import asyncio
import logging
from dataclasses import dataclass

import httpx2
from pydantic import TypeAdapter, ValidationError

from learniverse.kernel.errors import Unavailable
from learniverse.modules.ingest.domain.documents import Kind
from learniverse.modules.ingest.domain.pictures import jpeg
from learniverse.modules.ingest.domain.readings import CannotRead, Line, Opened, Unreadable, sound
from learniverse.modules.ingest.domain.refusals import Refused

# The extractor gives up after 15 minutes. A little more, so that its own answer arrives.
DEADLINE_S = 930.0
MOVE_S = 30.0
# The lines, then the pictures.
MOST_SAID, MOST_BYTES = 10_000_000, 60_000_000
LONGEST_SIDE = 2000
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Read:
    """The first line of an answer. `pictures` are sizes, 0 for a page without one."""

    pages: list[list[Line]]
    pictures: list[int]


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

    async def read(self, kind: Kind, content: bytes) -> Opened:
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
            # Beside the other work of this process: there can be 50 MB of pictures.
            return await asyncio.to_thread(_opened, said)
        except (ValidationError, Refused, ValueError):
            # What was wrong can hold words of the page, or words made to be read here.
            log.warning("the extractor did not answer with lines on a page")
            raise CannotRead("unreadable") from None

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


def _opened(said: bytes) -> Opened:
    """Raise when one thing is not as it should be: who opened the file of a stranger is not believed."""
    first, _, rest = said.partition(b"\n")
    if len(first) > MOST_SAID:
        raise ValueError("too much text")
    read = READ.validate_json(first, strict=True, extra="forbid")
    if not sound(read.pages) or len(read.pictures) != len(read.pages) or sum(read.pictures) != len(rest):
        raise ValueError("not lines on a page")
    pictures: list[bytes | None] = []
    start = 0
    for size in read.pictures:
        # Less than nothing is an empty picture, and that is refused.
        pictures.append(_picture(rest[start : start + size]) if size else None)
        start += size
    return Opened(read.pages, pictures)


def _picture(content: bytes) -> bytes:
    """Like a photo that somebody sends: what is not the picture is taken away."""
    picture = jpeg(content)
    if max(picture.width, picture.height) > LONGEST_SIDE or not content.startswith(b"\xff\xd8\xff"):
        raise ValueError("not a picture of a page")
    return picture.content
