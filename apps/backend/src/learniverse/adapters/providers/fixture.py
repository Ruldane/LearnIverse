"""An invented provider. It costs nothing, reaches nobody, and never looks like a real model."""

import json
from collections.abc import Mapping

from learniverse.ai.context.wanted import LANGUAGES
from learniverse.ai.gateway.contracts import Ok, Order, Outcome, Unavailable, Usage


def _lesson(objective: str, explanation: str) -> str:
    """The third fact says the explanation. The numbers go from far apart to close."""
    strips, pizzas = [(2, 10), (3, 9), (4, 8), (6, 9), (7, 8)], [(2, 8), (3, 6), (4, 5)]
    lesson = {
        "version": "lesson.v1",
        "objective": objective,
        "explanations": [{"text": explanation, "evidence": ["ev_3"]}],
        "example": {"one": 5, "other": 11},
        "strips": [{"one": one, "other": other} for one, other in strips],
        "pizzas": [{"one": one, "other": other} for one, other in pizzas],
    }
    return json.dumps({"lesson": lesson})


FRENCH = _lesson(
    "Leçon inventée pour les essais : dire quelle part est la plus grande.",
    "Imagine deux rubans de la même longueur. Plus tu coupes de parts égales, plus chaque part est petite.",
)
ENGLISH = _lesson(
    "Invented for the trials: say which part is bigger.",
    "Picture two ribbons of the same length. The more equal parts you cut, the smaller each part is.",
)
# One answer for each purpose, written by hand. A second one when the order wants French.
ANSWERS: Mapping[str, str] = {"probe": '{"reply": "ready"}', "lesson": ENGLISH, "lesson fr": FRENCH}


class FixtureProvider:
    name, model = "fixture", "fixture/1"

    def __init__(self, answers: Mapping[str, str] = ANSWERS) -> None:
        self._answers = answers

    async def ask(self, order: Order) -> Outcome:
        french = self._answers.get(f"{order.purpose} fr") if LANGUAGES["fr"] in order.instructions else None
        text = french or self._answers.get(order.purpose)
        if text is None:
            return Unavailable(reason="no_fixture")
        return Ok(text=text, usage=Usage(input_tokens=0, output_tokens=0))
