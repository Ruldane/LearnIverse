"""A file that arrives. It is held in memory, so there are few places, and nobody keeps one by being slow."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from starlette.requests import ClientDisconnect

from learniverse.kernel.errors import Unavailable
from learniverse.transports.http.errors import ApiError


class Reception:
    """At most three files of 50 MB at the same time. A telephone sends 15 MB in two minutes at 1 Mbit/s."""

    def __init__(self, at_once: int = 3, silence_s: float = 15, whole_s: float = 300) -> None:
        self._at_once, self._silence_s, self._whole_s = at_once, silence_s, whole_s
        self._here: set[UUID] = set()

    @asynccontextmanager
    async def place(self, person: UUID) -> AsyncIterator[None]:
        """One for each person. Raise `Unavailable`: trying again later works."""
        if person in self._here or len(self._here) >= self._at_once:
            raise Unavailable("reception: no place")
        self._here.add(person)
        try:
            yield
        finally:
            self._here.discard(person)

    async def read(self, stream: AsyncIterator[bytes], largest: int) -> bytes:
        pieces: list[bytes] = []
        size = 0
        try:
            async with asyncio.timeout(self._whole_s):
                while True:
                    async with asyncio.timeout(self._silence_s):
                        piece = await anext(stream, None)
                    if piece is None:
                        return b"".join(pieces)
                    size += len(piece)
                    if size > largest:
                        raise ApiError(413, "too_large")
                    pieces.append(piece)
        except (TimeoutError, ClientDisconnect):
            raise ApiError(408, "too_slow") from None
