"""A child says their answer, as long as an adult allows it."""

from collections.abc import Awaitable, Callable

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.learners.public import Microphones
from learniverse.modules.media.domain import Heard, MicrophoneClosed, NotASound
from learniverse.modules.media.ports import Listener


class SpokenAnswers:
    def __init__(self, microphones: Microphones, listener: Listener) -> None:
        self._microphones, self._listener = microphones, listener

    async def understand(
        self,
        actor: Actor,
        receive: Callable[[], Awaitable[bytes]],
        language: Language,
        first: int,
        second: int,
    ) -> Heard:
        """Raise `MicrophoneClosed`, `NotASound`, `NoActiveProfile` or `Unavailable`."""
        await self._certainly_allowed(actor)
        sound = await receive()
        if not sound or len(sound) % 2:
            raise NotASound
        heard = await self._listener.hear(sound, language, first, second)
        # Taken back meanwhile: what was understood is thrown away.
        await self._certainly_allowed(actor)
        return heard

    async def _certainly_allowed(self, actor: Actor) -> None:
        if await self._microphones.mine(actor) != "answering":
            raise MicrophoneClosed
