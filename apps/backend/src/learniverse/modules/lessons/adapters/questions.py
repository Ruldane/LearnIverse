"""Questions in words, from the files next to this module, one for each language."""

import json
from pathlib import Path
from typing import get_args

from learniverse.kernel.language import Language
from learniverse.modules.lessons.domain import Question, Scene

CONTENT = Path(__file__).parent.parent / "content"


class WrittenQuestions:
    """Read once. A missing text stops the process when it starts, not the lesson of a child."""

    def __init__(self) -> None:
        self._texts: dict[tuple[Scene, Language], str] = {}
        for language in get_args(Language):
            written = json.loads((CONTENT / f"{language}.json").read_text(encoding="utf-8"))
            for scene in get_args(Scene):
                self._texts[scene, language] = written[scene]

    def of(self, question: Question, language: Language) -> str:
        return self._texts[question.scene, language].format(first=question.first, second=question.second)
