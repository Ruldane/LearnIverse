"""Problems in words, from the files next to this module, one for each language."""

import json
from pathlib import Path
from typing import get_args

from learniverse.kernel.language import Language
from learniverse.modules.lessons.domain import PROBLEMS, Ask, Step

CONTENT = Path(__file__).parent.parent / "content"


class WrittenProblems:
    """Read once. A missing text stops the process when it starts, not the problem of a child."""

    def __init__(self) -> None:
        self._texts: dict[tuple[str, str, Language], str] = {}
        steps = [step for problem in PROBLEMS.values() for step in problem]
        asks = [ask for step in steps for ask in (step.ask, step.smaller) if ask]
        for language in get_args(Language):
            written = json.loads((CONTENT / f"problems.{language}.json").read_text(encoding="utf-8"))
            for step in steps:
                self._texts["story", step.story, language] = written["stories"][step.story]
                self._texts["help", step.ask.name, language] = written["help"][step.ask.name]
                self._texts["solution", step.ask.name, language] = written["solutions"][step.ask.name]
            for ask in asks:
                self._texts["ask", ask.name, language] = written["asks"][ask.name]
                for choice in ask.choices:
                    self._texts["choice", choice, language] = written["choices"][choice]

    def story(self, step: Step, language: Language) -> str:
        return self._texts["story", step.story, language]

    def ask(self, ask: Ask, language: Language) -> str:
        return self._texts["ask", ask.name, language]

    def choice(self, choice: str, language: Language) -> str:
        return self._texts["choice", choice, language]

    def help(self, step: Step, language: Language) -> str:
        return self._texts["help", step.ask.name, language]

    def solution(self, step: Step, language: Language) -> str:
        return self._texts["solution", step.ask.name, language]
