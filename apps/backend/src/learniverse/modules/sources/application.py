"""The registry as it stands on one day."""

from dataclasses import dataclass
from datetime import date

from learniverse.modules.sources.domain import Source, State, Use, allowed, state
from learniverse.modules.sources.ports import Registry


@dataclass(frozen=True)
class SourceOnADay(Source):
    state: State
    # Empty when nobody has read a page that allows something.
    allowed: list[Use]


class Sources:
    def __init__(self, registry: Registry) -> None:
        self._registry = registry

    def all(self) -> list[Source]:
        return self._registry.all()

    def on(self, day: date) -> list[SourceOnADay]:
        return [
            SourceOnADay(**vars(source), state=state(source, day), allowed=allowed(source))
            for source in self._registry.all()
        ]
