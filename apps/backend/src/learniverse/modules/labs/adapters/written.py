"""Conversations from the files next to this module, one for each language."""

from pathlib import Path
from typing import get_args

from pydantic import TypeAdapter

from learniverse.kernel.language import Language
from learniverse.modules.labs.domain import Scene

CONTENT = Path(__file__).parent.parent / "content"
SCENES = TypeAdapter(list[Scene])


class WrittenScenes:
    """Read once. A missing sentence stops the process when it starts, not the page of a child."""

    def __init__(self) -> None:
        self._scenes: dict[Language, list[Scene]] = {
            language: SCENES.validate_json((CONTENT / f"{language}.json").read_bytes())
            for language in get_args(Language)
        }

    def all(self, language: Language) -> list[Scene]:
        return self._scenes[language]
