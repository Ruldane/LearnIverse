"""The usual questions, from the files next to this module, one for each language."""

from pathlib import Path
from typing import get_args

from pydantic import BaseModel, ConfigDict, TypeAdapter

from learniverse.kernel.language import Language
from learniverse.kernel.phrases import phrase
from learniverse.modules.lessons.application.usual_questions import UsualQuestion

CONTENT = Path(__file__).parent.parent / "content"


class _Written(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    asked: list[str]
    text: str


class WrittenUsualQuestions:
    """Read once. A question that could never be found stops the process when it starts."""

    def __init__(self) -> None:
        self._usual: dict[Language, list[UsualQuestion]] = {
            language: _read(language) for language in get_args(Language)
        }

    def all(self, language: Language) -> list[UsualQuestion]:
        return self._usual[language]


def _read(language: Language) -> list[UsualQuestion]:
    written = TypeAdapter(list[_Written]).validate_json((CONTENT / f"usual.{language}.json").read_bytes())
    return [UsualQuestion(one.name, tuple(map(phrase, one.asked)), one.text) for one in written]
