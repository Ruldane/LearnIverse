"""What this module needs from outside."""

from typing import Protocol

from learniverse.kernel.language import Language
from learniverse.modules.media.domain import Heard, HeardLine


class Speaker(Protocol):
    """It receives words and nothing about who listens."""

    async def say(self, text: str, language: Language) -> bytes:
        """A sound, as a WAV file. Raise `Unavailable`."""
        ...


class Listener(Protocol):
    """It receives a sound and nothing about who speaks. The words stay there."""

    async def hear(self, sound: bytes, language: Language, first: int, second: int) -> Heard:
        """Which of the two pieces was said, each by the number of parts of its whole. Raise `Unavailable`."""
        ...

    async def hear_line(self, sound: bytes, language: Language, lines: tuple[str, ...]) -> HeardLine:
        """Which of these three lines was said. Raise `Unavailable`."""
        ...
