"""The process that opens the web, asked to go as a robot. It gives a digest, never a text. See ADR 0061."""

import asyncio
import re
from dataclasses import dataclass

import httpx2
from pydantic import TypeAdapter, ValidationError

from learniverse.kernel.errors import Unavailable
from learniverse.modules.sources.domain import SHA256

# The fetcher gives up after a minute. A little more, so that its own answer arrives.
DEADLINE_S = 75.0
# An answer is one short line. What is longer is not one.
MOST_BYTES = 1000
CODE = re.compile(r"[a-z_]{1,40}")


@dataclass(frozen=True)
class Seen:
    sha256: str


@dataclass(frozen=True)
class DidNot:
    code: str


SEEN, DID_NOT = TypeAdapter(Seen), TypeAdapter(DidNot)


class HttpLookout:
    def __init__(
        self,
        origin: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        deadline_s: float = DEADLINE_S,
    ) -> None:
        self._address, self._transport, self._deadline_s = f"{origin}/look", transport, deadline_s

    async def look(self, url: str) -> str | None:
        try:
            async with asyncio.timeout(self._deadline_s):
                status, said = await self._ask(url)
        except TimeoutError:
            raise Unavailable("fetcher: too slow") from None
        except httpx2.HTTPError as error:
            raise Unavailable(f"fetcher: {type(error).__name__}") from None
        try:
            if status == 200:
                return _digest(said)
            code = DID_NOT.validate_json(said, extra="forbid").code
        except ValidationError:
            code = ""
        if (status, code) == (422, "not_found"):
            return None
        # A word that is not one of ours was perhaps written by a stranger: it stays out of the log.
        raise Unavailable(f"fetcher: {code if CODE.fullmatch(code) else 'no answer'}")

    async def _ask(self, url: str) -> tuple[int, bytes]:
        async with (
            httpx2.AsyncClient(
                transport=self._transport, timeout=self._deadline_s, trust_env=False
            ) as client,
            client.stream("POST", self._address, content=url.encode()) as answer,
        ):
            said = b""
            async for piece in answer.aiter_bytes():
                said += piece
                if len(said) > MOST_BYTES:
                    raise Unavailable("fetcher: no answer")
            return answer.status_code, said


def _digest(said: bytes) -> str:
    sha256 = SEEN.validate_json(said, extra="forbid").sha256
    if not SHA256.fullmatch(sha256):
        raise Unavailable("fetcher: no answer")
    return sha256
