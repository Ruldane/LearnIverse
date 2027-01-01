"""Does what a child did for days still agree with what an adult wrote? Only the adult changes it."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal

from learniverse.modules.assessment.public import Finished, remembered
from learniverse.modules.learners.public import Pace

# Once can be a bad day. Our choice: no teacher has checked it, see ADR 0056.
DAYS_STOPPED = 2


@dataclass(frozen=True)
class Reasons:
    """Facts for an adult, never a level."""

    pace: Pace
    because: Literal["found_again", "stopped"]
    days: int


def reasons_to_change(pace: Pace | None, written_on: date, lessons: Sequence[Finished]) -> Reasons | None:
    """The oldest first. What the adult could know when they wrote is not an argument."""
    since = [one for one in lessons if one.on > written_on]
    if pace == "rebuild":
        memory = remembered(since)
        if memory and memory.state == "still_there":
            return Reasons("steady", "found_again", memory.days)
    if pace == "accelerate":
        days = _stopped(since)
        if days >= DAYS_STOPPED:
            return Reasons("steady", "stopped", days)
    return None


def _stopped(lessons: Sequence[Finished]) -> int:
    """On how many days did the last lessons stop before the end, without one that was found since?"""
    days: set[date] = set()
    for lesson in reversed(lessons):
        if lesson.reached:
            break
        days.add(lesson.on)
    return len(days)
