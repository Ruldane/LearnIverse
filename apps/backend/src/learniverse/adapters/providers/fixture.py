"""An invented provider. It costs nothing, reaches nobody, and never looks like a real model."""

from collections.abc import Mapping

from learniverse.ai.gateway.contracts import Ok, Order, Outcome, Unavailable, Usage

# One answer for each purpose, written by hand.
ANSWERS: Mapping[str, str] = {"probe": '{"reply": "ready"}'}


class FixtureProvider:
    name, model = "fixture", "fixture/1"

    def __init__(self, answers: Mapping[str, str] = ANSWERS) -> None:
        self._answers = answers

    async def ask(self, order: Order) -> Outcome:
        text = self._answers.get(order.purpose)
        if text is None:
            return Unavailable(reason="no_fixture")
        return Ok(text=text, usage=Usage(input_tokens=0, output_tokens=0))
