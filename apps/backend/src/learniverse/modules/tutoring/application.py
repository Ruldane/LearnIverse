"""Where a child is in a lesson. Computed again each time from their answers, and from the help they asked."""

from collections.abc import Sequence
from dataclasses import dataclass

from learniverse.modules.assessment.public import Observation
from learniverse.modules.lessons.public import Part, Question


@dataclass(frozen=True)
class Place:
    # None at the end.
    question: Question | None
    helped: bool = False
    # The child asked before answering. Otherwise help comes after a difficulty.
    help_asked: bool = False
    # At the end only: every part was reached without help.
    reached: bool = False


def place_after(
    lesson: Sequence[Part], observed: Sequence[Observation], help_turn: int | None = None
) -> Place:
    """A question is asked at most twice, the second time with help. So a lesson always ends.

    `help_turn` is the last question for which the child asked for help.
    """
    asked = help_turn == len(observed) + 1
    answers = iter(observed)
    for part in lesson:
        in_a_row = 0
        for question in part.questions:
            first = next(answers, None)
            if first is None:
                return Place(question, helped=asked, help_asked=asked)
            if first == "independent_correct":
                in_a_row += 1
            else:
                in_a_row = 0
                # Right at once, with the help that was asked: another question comes.
                if first != "assisted_correct" and next(answers, None) is None:
                    return Place(question, helped=True)
            if in_a_row == part.in_a_row:
                break
        else:
            return Place(None)
    return Place(None, reached=True)
