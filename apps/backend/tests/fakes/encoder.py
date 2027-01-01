"""An encoder that knows a few subjects, and remembers what it received. Each line is a passage."""

from collections.abc import Callable, Sequence
from math import sqrt

from learniverse.kernel.errors import Unavailable
from learniverse.modules.retrieval.public import NUMBERS, Meaning, Meanings, Passage

SUBJECTS = (
    ("gâteau", "tarte", "parts", "partager", "couper", "cake"),
    ("rivière", "fleuve", "river"),
    ("chat", "chien", "animal"),
)


class FakeEncoder:
    space = "fake/1"

    def __init__(self, *, stopped: bool = True) -> None:
        self.stopped = stopped
        self.questions: list[str] = []
        self.pages: list[list[str]] = []
        self.meanwhile: Callable[[], object] = lambda: None

    async def question(self, words: str) -> Meaning:
        self.questions.append(words)
        self._answer()
        return Meaning(self.space, _numbers(words))

    async def page(self, lines: Sequence[str]) -> Meanings:
        self.pages.append(list(lines))
        self.meanwhile()
        self._answer()
        return Meanings(
            self.space, [Passage(at, at, _numbers(line)) for at, line in enumerate(lines) if line.strip()]
        )

    def _answer(self) -> None:
        if self.stopped:
            raise Unavailable("encoder")


def _numbers(said: str) -> list[float]:
    """How much of each subject, and something that no subject has."""
    counts = [float(sum(said.lower().count(word) for word in words)) for words in SUBJECTS]
    numbers = [*counts, 0.1] + [0.0] * (NUMBERS - len(counts) - 1)
    length = sqrt(sum(one * one for one in numbers))
    return [one / length for one in numbers]
