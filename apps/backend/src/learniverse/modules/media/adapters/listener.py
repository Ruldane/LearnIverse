"""The process that listens, reached over a network that has no way out. See ADR 0072."""

import asyncio
import json
from collections.abc import Mapping

import httpx2

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.media.domain import Heard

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


class HttpListener:
    """Asks once: a child can speak again. An error never holds what was received."""

    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        deadline_s: float = DEADLINE_S,
    ) -> None:
        self._address = f"{origin}/answer"
        self._transport, self._deadline_s = transport, deadline_s

    async def hear(self, sound: bytes, language: Language, first: int, second: int) -> Heard:
        asked = {"language": language, "first": str(first), "second": str(second)}
        try:
            # The timeout of the client starts again at each piece received. This one does not.
            async with (
                asyncio.timeout(self._deadline_s),
                httpx2.AsyncClient(
                    transport=self._transport, timeout=self._deadline_s, trust_env=False
                ) as client,
            ):
                answer = await client.post(self._address, params=asked, content=sound)
        except (httpx2.HTTPError, TimeoutError) as error:
            raise Unavailable(f"listener: {type(error).__name__}") from None
        if answer.status_code != 200:
            raise Unavailable(f"listener: status {answer.status_code}")
        heard = _heard_in(answer.content)
        if heard is None:
            raise Unavailable("listener: not an answer")
        return heard


def _heard_in(content: bytes) -> Heard | None:
    """One of four words, and nothing next to it."""
    try:
        said = json.loads(content) if len(content) <= MOST_BYTES else None
    except ValueError:
        return None
    match said:
        case {"heard": str(heard), **more} if not more:
            return ANSWERS.get(heard)
    return None
