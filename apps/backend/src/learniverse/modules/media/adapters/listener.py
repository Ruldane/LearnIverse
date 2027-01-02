"""The process that listens, reached over a network that has no way out. See ADR 0072."""

import asyncio
import json
from collections.abc import Mapping

import httpx2

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.media.domain import Heard, HeardLine

# It takes a tenth of a second, and several on a computer that is busy.
DEADLINE_S = 6.0
# An answer is one word.
MOST_BYTES = 1_000
ANSWERS: Mapping[str, Heard] = {
    "first": "first",
    "second": "second",
    "unsure": "unsure",
    "nothing": "nothing",
}
LINES: Mapping[str, HeardLine] = {
    "first": "first",
    "second": "second",
    "third": "third",
    "nothing": "nothing",
}


class HttpListener:
    """Asks once: a child can speak again. An error never holds what was received."""

    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        deadline_s: float = DEADLINE_S,
    ) -> None:
        self._origin = origin
        self._transport, self._deadline_s = transport, deadline_s

    async def hear(self, sound: bytes, language: Language, first: int, second: int) -> Heard:
        asked = (("language", language), ("first", str(first)), ("second", str(second)))
        return await self._ask("/answer", asked, sound, ANSWERS)

    async def hear_line(self, sound: bytes, language: Language, lines: tuple[str, ...]) -> HeardLine:
        asked = (("language", language), *(("line", line) for line in lines))
        return await self._ask("/line", asked, sound, LINES)

    async def _ask[T](
        self, path: str, asked: tuple[tuple[str, str], ...], sound: bytes, results: Mapping[str, T]
    ) -> T:
        try:
            # The timeout of the client starts again at each piece received. This one does not.
            async with (
                asyncio.timeout(self._deadline_s),
                httpx2.AsyncClient(
                    transport=self._transport, timeout=self._deadline_s, trust_env=False
                ) as client,
            ):
                answer = await client.post(f"{self._origin}{path}", params=asked, content=sound)
        except (httpx2.HTTPError, TimeoutError) as error:
            raise Unavailable(f"listener: {type(error).__name__}") from None
        if answer.status_code != 200:
            raise Unavailable(f"listener: status {answer.status_code}")
        heard = results.get(_heard_in(answer.content))
        if heard is None:
            raise Unavailable("listener: not an answer")
        return heard


def _heard_in(content: bytes) -> str:
    """One word, and nothing next to it. Empty for anything else."""
    try:
        said = json.loads(content) if len(content) <= MOST_BYTES else None
    except ValueError:
        return ""
    match said:
        case {"heard": str(heard), **more} if not more:
            return heard
    return ""
