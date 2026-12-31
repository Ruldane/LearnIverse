"""Statements from the files next to this module, one for each language."""

import json
from pathlib import Path
from typing import get_args

from learniverse.kernel.language import Language
from learniverse.modules.lessons.domain import ActivityName

CONTENT = Path(__file__).parent.parent / "content"


class WrittenStatements:
    """Read once. A missing text stops the process when it starts, not the lesson of a child."""

    def __init__(self) -> None:
        names, languages = get_args(ActivityName.__value__), get_args(Language)
        written = {
            language: json.loads((CONTENT / f"{language}.json").read_text(encoding="utf-8"))
            for language in languages
        }
        self._texts: dict[tuple[ActivityName, Language], str] = {
            (name, language): written[language][name] for name in names for language in languages
        }

    def of(self, name: ActivityName, language: Language) -> str:
        return self._texts[name, language]
