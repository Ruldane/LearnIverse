"""What a child writes in the lesson. Danger is looked for before anything can answer, see ADR 0074."""

import asyncio
import logging
from dataclasses import dataclass

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.lessons.public import UsualQuestions, answer_to
from learniverse.modules.safeguarding.public import Alerts, Guard

MOST_LETTERS = 200
# The help numbers wait for this: a child must not look at an empty page because a database is slow.
TELLING_S = 3.0
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class InDanger:
    """`told` is false when the alert could not be kept: the page must not promise it."""

    told: bool


@dataclass(frozen=True)
class Answered:
    """`text` is ours, written before. None when this is not a usual question."""

    text: str | None
    sad: bool


class Questions:
    def __init__(self, guard: Guard, alerts: Alerts, usual: UsualQuestions) -> None:
        self._guard, self._alerts, self._usual = guard, alerts, usual

    async def ask(self, actor: Actor, language: Language, written: str) -> InDanger | Answered:
        """Raise `NoActiveProfile`: an adult has nothing to ask here. No word is kept or logged."""
        if actor.profile_id is None:
            raise NoActiveProfile
        concern = await self._guard.concern(written)
        if concern == "danger":
            return InDanger(await self._tell(actor))
        found = answer_to(self._usual.all(language), written)
        return Answered(found.text if found else None, sad=concern == "sad")

    async def _tell(self, actor: Actor) -> bool:
        try:
            async with asyncio.timeout(TELLING_S):
                await self._alerts.keep(actor, "written")
        except Exception as error:
            # Whatever broke, the child gets the numbers, and reads that nobody was told.
            log.error("an alert was not kept: %s", type(error).__name__)
            return False
        return True
