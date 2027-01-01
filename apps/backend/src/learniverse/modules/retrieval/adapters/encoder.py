"""The process that gives a meaning as numbers, reached over a network where nobody else is. See ADR 0035."""

import asyncio
from collections.abc import Sequence
from typing import Annotated

import httpx2
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, ValidationError

from learniverse.kernel.errors import Unavailable
from learniverse.modules.retrieval.domain import NUMBERS, Meaning, Meanings, Passage

# A person waits for a question. It takes 14 ms, or 50 ms while a page is read.
QUESTION_S = 3.0
# A page takes ten seconds at most on a small computer.
PAGE_S = 60.0
MOST_PASSAGES = 200
# Each number has about 20 characters.
MOST_BYTES = 3_000_000


class Told(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


type Space = Annotated[str, Field(min_length=1, max_length=100)]
type Vector = Annotated[list[FiniteFloat], Field(min_length=NUMBERS, max_length=NUMBERS)]


class ToldPassage(Told):
    first: Annotated[int, Field(ge=0)]
    last: int
    vector: Vector


class ToldQuestion(Told):
    space: Space
    vector: Vector


class ToldPage(Told):
    space: Space
    passages: Annotated[list[ToldPassage], Field(max_length=MOST_PASSAGES)]


class HttpEncoder:
    """Asks once. Anything else than a good answer is `Unavailable`, without a word of what was asked."""

    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        question_s: float = QUESTION_S,
        page_s: float = PAGE_S,
    ) -> None:
        self._origin, self._transport = origin, transport
        self._question_s, self._page_s = question_s, page_s

    async def question(self, words: str) -> Meaning:
        told = await self._ask("/question", {"words": words}, ToldQuestion, self._question_s)
        return Meaning(told.space, told.vector)

    async def page(self, lines: Sequence[str]) -> Meanings:
        told = await self._ask("/page", {"lines": list(lines)}, ToldPage, self._page_s)
        if any(not one.first <= one.last < len(lines) for one in told.passages):
            raise Unavailable("encoder: a passage is not in its page")
        return Meanings(told.space, [Passage(one.first, one.last, one.vector) for one in told.passages])

    async def _ask[T: Told](self, path: str, asked: object, kind: type[T], seconds: float) -> T:
        try:
            async with asyncio.timeout(seconds):
                status, said = await self._send(path, asked, seconds)
        except TimeoutError:
            raise Unavailable("encoder: too slow") from None
        except httpx2.HTTPError as error:
            raise Unavailable(f"encoder: {type(error).__name__}") from None
        if status != 200:
            raise Unavailable(f"encoder: status {status}")
        try:
            return kind.model_validate_json(said)
        except ValidationError:
            raise Unavailable("encoder: not a meaning") from None

    async def _send(self, path: str, asked: object, seconds: float) -> tuple[int, bytes]:
        """No more than `MOST_BYTES`, whatever is sent."""
        said = bytearray()
        async with (
            httpx2.AsyncClient(transport=self._transport, timeout=seconds, trust_env=False) as client,
            client.stream(
                "POST", f"{self._origin}{path}", json=asked, headers={"Accept-Encoding": "identity"}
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
