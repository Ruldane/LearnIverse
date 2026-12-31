"""Which activity opens the first lesson of maths."""

from learniverse.modules.learners.public import Pace
from learniverse.modules.lessons.domain import ActivityName

# Without an answer, the middle: too easy or too hard would be a guess about the child.
UNSAID: Pace = "steady"
FIRST_IN_MATHS: dict[Pace, ActivityName] = {
    # Equal parts that can be drawn: what the two others are built on.
    "rebuild": "biscuits",
    # A proportion through one person.
    "steady": "chocolate",
    # The same idea turned around, with a number that does not divide at first sight.
    "accelerate": "flour",
}


def first_in_maths(pace: Pace | None) -> ActivityName:
    return FIRST_IN_MATHS[pace or UNSAID]
