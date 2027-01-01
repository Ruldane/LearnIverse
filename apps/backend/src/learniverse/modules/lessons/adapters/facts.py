"""What is true of unit fractions, from the files next to this module, one for each language."""

import json
from pathlib import Path
from typing import get_args

from learniverse.kernel.language import Language
from learniverse.modules.lessons.domain import Fact

CONTENT = Path(__file__).parent.parent / "content"


class WrittenFacts:
    """Read once. A missing text stops the process when it starts, not a lesson."""

    def __init__(self) -> None:
        languages: tuple[Language, ...] = get_args(Language)
        self._facts = {language: _read(language) for language in languages}

    def of(self, language: Language) -> list[Fact]:
        return self._facts[language]


def _read(language: Language) -> list[Fact]:
    written: dict[str, str] = json.loads((CONTENT / f"facts.{language}.json").read_text(encoding="utf-8"))
    return [Fact(name, text) for name, text in written.items()]
