"""A listener that remembers what it received. A test says what it understands, and what happens meanwhile."""

import asyncio
from collections.abc import Callable

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.media.public import Heard


class FakeListener:
    def __init__(self) -> None:
        self.received: list[tuple[bytes, Language, int, int]] = []
        self.understands: Heard = "first"
        self.stopped = False
        self.takes_s = 0.0
        self.meanwhile: Callable[[], object] = lambda: None

    async def hear(self, sound: bytes, language: Language, first: int, second: int) -> Heard:
        self.received.append((sound, language, first, second))
        self.meanwhile()
        await asyncio.sleep(self.takes_s)
        if self.stopped:
            raise Unavailable("listener")
        return self.understands
