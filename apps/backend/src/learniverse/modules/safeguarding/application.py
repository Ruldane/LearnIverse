"""What a child wrote is read for danger, see ADR 0074. The loop that tells the owner: ADR 0049."""

import asyncio
import logging
from collections.abc import Iterable
from contextlib import suppress

from learniverse.kernel.errors import Unavailable
from learniverse.modules.retrieval.public import Encoder
from learniverse.modules.safeguarding.domain import Concern, Sense, Sign, sign_in
from learniverse.modules.safeguarding.ports import AlertDesk, Postbox

IDLE_S = 2.0
log = logging.getLogger(__name__)


class Guard:
    """Two readers, since each one misses what the other sees. One that says danger is enough."""

    def __init__(self, signs: Iterable[Sign], encoder: Encoder, sense: Sense) -> None:
        self._signs, self._encoder, self._sense = tuple(signs), encoder, sense

    async def concern(self, written: str) -> Concern | None:
        by_words = sign_in(self._signs, written)
        if by_words == "danger":
            # Nothing to wait for.
            return by_words
        try:
            meaning = await self._encoder.question(written)
            by_meaning = self._sense.concern(meaning.space, meaning.vector)
        except (Unavailable, ValueError) as error:
            log.error("a question was read for danger by its words only: %s", error)
            return by_words
        return "danger" if by_meaning == "danger" else by_words or by_meaning


class AlertSender:
    def __init__(self, desk: AlertDesk, postbox: Postbox, *, idle: float = IDLE_S) -> None:
        self._desk, self._postbox, self._idle = desk, postbox, idle

    async def run(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            try:
                found = await self.once()
            except Exception as error:
                # Whatever broke, the next alert must still find somebody here.
                log.error("alerts: %s", type(error).__name__)
                found = False
            if not found:
                with suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), self._idle)

    async def once(self) -> bool:
        """False when nothing waits. The database decides when one that did not leave is taken again."""
        alert = await self._desk.next()
        if alert is None:
            return False
        try:
            await self._postbox.post(alert)
        except Unavailable as problem:
            log.error("alert %s did not leave, try %d: %s", alert.id, alert.tries, problem)
            return True
        await self._desk.left(alert.id)
        return True
