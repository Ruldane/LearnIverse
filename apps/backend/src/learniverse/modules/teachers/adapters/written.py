"""Teachers from the files next to this module, one for each language."""

import json
from pathlib import Path
from typing import get_args

from learniverse.kernel.language import Language
from learniverse.modules.teachers.domain import NAMES, Teacher

CONTENT = Path(__file__).parent.parent / "content"


class WrittenTeachers:
    """Read once. A missing sentence stops the process when it starts, not the page of a child."""

    def __init__(self) -> None:
        self._teachers: dict[Language, list[Teacher]] = {}
        for language in get_args(Language):
            words = json.loads((CONTENT / f"{language}.json").read_text(encoding="utf-8"))
            self._teachers[language] = [Teacher(id=id, name=name, **words[id]) for id, name in NAMES.items()]

    def all(self, language: Language) -> list[Teacher]:
        return self._teachers[language]
