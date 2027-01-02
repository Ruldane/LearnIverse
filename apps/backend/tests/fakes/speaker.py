"""A speaker that remembers what it received, and that can be stopped. What it gives is not a real sound."""

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language


class FakeSpeaker:
    def __init__(self) -> None:
        self.received: list[tuple[str, Language]] = []
        self.stopped = False

    async def say(self, text: str, language: Language) -> bytes:
        self.received.append((text, language))
        if self.stopped:
            raise Unavailable("speaker")
        return b"RIFF" + language.encode()
