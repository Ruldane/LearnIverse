"""Where a child is in their problem. Computed again each time from the answers."""

from collections.abc import Sequence
from dataclasses import dataclass

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.public import Observation, ProblemAnswers, Run
from learniverse.modules.learners.public import StartingPaces
from learniverse.modules.lessons.public import PROBLEMS, ActivityName, Ask, Step, first_in_maths


@dataclass(frozen=True)
class ProblemPlace:
    # The step that waits, or the one that was too hard. None when each one was found.
    step: Step | None
    # None at the end.
    ask: Ask | None
    helped: bool = False


def problem_after(steps: Sequence[Step], observed: Sequence[Observation]) -> ProblemPlace:
    """What is asked again comes with help, after one smaller question. So a problem always ends."""
    answers = iter(observed)
    for step in steps:
        first = next(answers, None)
        if first is None:
            return ProblemPlace(step, step.ask)
        if first == "independent_correct":
            continue
        # Its answer shows where the difficulty is. Right or wrong, the help comes next.
        if step.smaller and next(answers, None) is None:
            return ProblemPlace(step, step.smaller)
        second = next(answers, None)
        if second is None:
            return ProblemPlace(step, step.ask, helped=True)
        if second != "assisted_correct":
            return ProblemPlace(step, None)
    return ProblemPlace(None, None)


@dataclass(frozen=True)
class OpenProblem:
    name: ActivityName
    run: Run

    @property
    def place(self) -> ProblemPlace:
        return problem_after(PROBLEMS[self.name], self.run.observed)


class Problems:
    """The problem of the child who is learning. Nobody is told why it is this one."""

    def __init__(self, paces: StartingPaces, answers: ProblemAnswers) -> None:
        self._paces = paces
        self._answers = answers

    async def at(self, actor: Actor, *, again: bool) -> OpenProblem:
        """`again` counts only once the last run has ended. It is not kept before an answer."""
        name = first_in_maths(await self._paces.of(actor, "mathematics"))
        last = OpenProblem(name, await self._answers.last_run(actor, name))
        if again and last.place.ask is None:
            return OpenProblem(name, Run(last.run.number + 1))
        return last
