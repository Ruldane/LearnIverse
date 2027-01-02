"""The registry as it stands on one day, and the watch that looks at its sources again."""

import asyncio
import logging
from contextlib import suppress
from dataclasses import dataclass
from datetime import date

from learniverse.kernel.errors import Unavailable
from learniverse.modules.sources.domain import (
    SinceRead,
    Source,
    State,
    Use,
    allowed,
    since_read,
    state,
    to_watch,
)
from learniverse.modules.sources.ports import LookDesk, Lookout, Looks, Registry

# Between two looks, whoever is next. The database decides how long one source is left in peace.
IDLE_S = 600.0
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class SourceOnADay(Source):
    state: State
    # Empty when nobody has read a page that allows something.
    allowed: list[Use]
    # Empty when nobody looked since it was read. Never said as "unchanged".
    since_read: SinceRead | None


class Sources:
    def __init__(self, registry: Registry, looks: Looks) -> None:
        self._registry, self._looks = registry, looks

    def all(self) -> list[Source]:
        return self._registry.all()

    async def on(self, day: date) -> list[SourceOnADay]:
        looks = await self._looks.all()
        return [
            SourceOnADay(
                **vars(source),
                state=state(source, day),
                allowed=allowed(source),
                since_read=since_read(source, looks.get(source.id)),
            )
            for source in self._registry.all()
        ]


class Watch:
    """One source at a time. What could not be seen changes nothing of what is known."""

    def __init__(self, registry: Registry, desk: LookDesk, lookout: Lookout, *, idle: float = IDLE_S) -> None:
        self._addresses = {source.id: source.url for source in registry.all() if to_watch(source)}
        self._desk, self._lookout, self._idle = desk, lookout, idle

    async def run(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            try:
                await self.once()
            except Exception as error:
                # Whatever broke, the next source must still find somebody here.
                log.error("sources: %s", type(error).__name__)
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), self._idle)

    async def once(self) -> bool:
        """False when every source is left in peace."""
        id = await self._desk.next(list(self._addresses))
        if id is None:
            return False
        try:
            sha256 = await self._lookout.look(self._addresses[id])
        except Unavailable as problem:
            log.warning("source %s was not looked at: %s", id, problem)
            return True
        await self._desk.keep(id, sha256)
        return True
