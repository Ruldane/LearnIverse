"""The process that speaks, reached over a network where nobody else is. See ADR 0070."""

import asyncio

import httpx2

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language

# The speaker gives up after 12 seconds. A little more, so that its own answer arrives.
DEADLINE_S = 13.0
# The longest text is about forty seconds of voice: 2 MB.
MOST_BYTES = 5_000_000


class HttpSpeaker:
    """Asks once: a child can touch the button again. An error never holds the words."""

    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        deadline_s: float = DEADLINE_S,
    ) -> None:
        self._address = f"{origin}/speech"
        self._transport, self._deadline_s = transport, deadline_s

    async def say(self, text: str, language: Language) -> bytes:
        try:
            # The timeout of the client starts again at each piece received. This one does not.
            async with asyncio.timeout(self._deadline_s):
                status, sound = await self._send({"text": text, "language": language})
        except (httpx2.HTTPError, TimeoutError) as error:
            raise Unavailable(f"speaker: {type(error).__name__}") from None
        if status != 200:
            raise Unavailable(f"speaker: status {status}")
        if sound[:4] != b"RIFF" or sound[8:12] != b"WAVE":
            raise Unavailable("speaker: not a sound")
        return sound

    async def _send(self, asked: dict[str, str]) -> tuple[int, bytes]:
        """No more than `MOST_BYTES`, whatever is sent."""
        sound = bytearray()
        async with (
            httpx2.AsyncClient(
                transport=self._transport, timeout=self._deadline_s, trust_env=False
            ) as client,
            client.stream(
                "POST", self._address, json=asked, headers={"Accept-Encoding": "identity"}
            ) as answer,
        ):
            if "content-encoding" in answer.headers:
                # Nobody asked for it, and a few bytes could become gigabytes.
                return answer.status_code, b""
            async for piece in answer.aiter_bytes():
                sound += piece
                if len(sound) > MOST_BYTES:
                    return answer.status_code, b""
            return answer.status_code, bytes(sound)
