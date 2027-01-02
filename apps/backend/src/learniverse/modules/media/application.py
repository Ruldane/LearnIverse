"""A child says their answer, or a line of a conversation, as long as an adult allows it."""

from collections.abc import Awaitable, Callable

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.learners.public import Microphones
from learniverse.modules.media.domain import Heard, HeardLine, MicrophoneClosed, NotASound
from learniverse.modules.media.ports import Listener

type Receive = Callable[[], Awaitable[bytes]]


class SpokenAnswers:
    def __init__(self, microphones: Microphones, listener: Listener) -> None:
        self._microphones, self._listener = microphones, listener

    async def understand(
        self, actor: Actor, receive: Receive, language: Language, first: int, second: int
    ) -> Heard:
        """Raise `MicrophoneClosed`, `NotASound`, `NoActiveProfile` or `Unavailable`."""
        return await self._while_allowed(
            actor, receive, lambda sound: self._listener.hear(sound, language, first, second)
        )

    async def understand_line(
        self, actor: Actor, receive: Receive, language: Language, lines: tuple[str, ...]
    ) -> HeardLine:
        """Raise the same."""
        return await self._while_allowed(
            actor, receive, lambda sound: self._listener.hear_line(sound, language, lines)
        )

    async def _while_allowed[T](
        self, actor: Actor, receive: Receive, hear: Callable[[bytes], Awaitable[T]]
    ) -> T:
        await self._certainly_allowed(actor)
        sound = await receive()
        if not sound or len(sound) % 2:
            raise NotASound
        heard = await hear(sound)
        # Taken back meanwhile: what was understood is thrown away.
        await self._certainly_allowed(actor)
        return heard

    async def _certainly_allowed(self, actor: Actor) -> None:
        if await self._microphones.mine(actor) != "answering":
            raise MicrophoneClosed
