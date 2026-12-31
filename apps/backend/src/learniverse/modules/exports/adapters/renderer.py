"""The process that prints, reached over a network where nobody else is."""

import asyncio
from collections.abc import Mapping
from typing import Any

import httpx2

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.exports.domain import Page, Paper

# The renderer gives up after 13 seconds. A little more, so that its own answer arrives.
DEADLINE_S = 15.0
MAX_BYTES = 5_000_000


class HttpRenderer:
    """Asks once: a person can press again, and a second request would add work to a busy process."""

    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        deadline_s: float = DEADLINE_S,
    ) -> None:
        self._address = f"{origin}/pdf"
        self._deadline_s = deadline_s
        self._transport = transport

    async def pdf(self, page: Page, language: Language, paper: Paper, document: Mapping[str, Any]) -> bytes:
        asked = {"page": page, "locale": language, "paper": paper, "document": document}
        try:
            # The timeout of the client starts again at each piece received. This one does not.
            async with asyncio.timeout(self._deadline_s), self._client() as client:
                answer = await client.post(self._address, json=asked)
        except (httpx2.HTTPError, TimeoutError) as error:
            raise Unavailable(f"renderer: {type(error).__name__}") from None
        if answer.status_code != 200:
            raise Unavailable(f"renderer: status {answer.status_code}")
        if not answer.content.startswith(b"%PDF-") or len(answer.content) > MAX_BYTES:
            raise Unavailable("renderer: not a file that can be sent")
        return answer.content

    def _client(self) -> httpx2.AsyncClient:
        """One for each file. A file takes a second, and nothing stays open between two."""
        return httpx2.AsyncClient(transport=self._transport, timeout=self._deadline_s, trust_env=False)
