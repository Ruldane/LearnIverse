"""Where a child is in a lesson. Computed again from their answers each time: nothing else moves them."""

from collections.abc import Sequence
from dataclasses import dataclass

from learniverse.modules.assessment.public import Observation
from learniverse.modules.lessons.public import Part, Question


@dataclass(frozen=True)
class Place:
    # None at the end.
    question: Question | None
    helped: bool = False
    # At the end only: every part was reached without help.
    reached: bool = False


def place_after(lesson: Sequence[Part], observed: Sequence[Observation]) -> Place:
    """A question is asked at most twice, the second time with help. So a lesson always ends."""
    answers = iter(observed)
    for part in lesson:
        in_a_row = 0
        for question in part.questions:
            first = next(answers, None)
            if first is None:
                return Place(question)
            if first == "independent_correct":
                in_a_row += 1
            else:
                in_a_row = 0
                if next(answers, None) is None:
                    return Place(question, helped=True)
            if in_a_row == part.in_a_row:
                break
        else:
            return Place(None)
    return Place(None, reached=True)
