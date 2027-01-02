"""What this module needs from outside."""

from typing import Protocol

from learniverse.kernel.language import Language


class Speaker(Protocol):
    """It receives words and nothing about who listens."""

    async def say(self, text: str, language: Language) -> bytes:
        """A sound, as a WAV file. Raise `Unavailable`."""
        ...
