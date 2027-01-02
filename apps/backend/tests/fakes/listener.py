"""A listener that remembers what it received. A test says what it understands, and what happens meanwhile."""

import asyncio
from collections.abc import Callable

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.media.public import Heard, HeardLine


class FakeListener:
    def __init__(self) -> None:
        self.received: list[tuple[bytes, Language, int, int]] = []
        self.understands: Heard = "first"
        self.lines: list[tuple[bytes, Language, tuple[str, ...]]] = []
        self.understands_line: HeardLine = "first"
        self.stopped = False
        self.takes_s = 0.0
        self.meanwhile: Callable[[], object] = lambda: None

    async def hear(self, sound: bytes, language: Language, first: int, second: int) -> Heard:
        self.received.append((sound, language, first, second))
        await self._work()
        return self.understands

    async def hear_line(self, sound: bytes, language: Language, lines: tuple[str, ...]) -> HeardLine:
        self.lines.append((sound, language, lines))
        await self._work()
        return self.understands_line

    async def _work(self) -> None:
        self.meanwhile()
        await asyncio.sleep(self.takes_s)
        if self.stopped:
            raise Unavailable("listener")
