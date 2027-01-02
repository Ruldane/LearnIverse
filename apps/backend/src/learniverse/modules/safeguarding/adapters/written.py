"""The signs of danger of each language, and what was learned from examples, from the files of this module."""

from pathlib import Path
from typing import get_args

from pydantic import TypeAdapter

from learniverse.kernel.language import Language
from learniverse.kernel.phrases import phrase
from learniverse.modules.safeguarding.domain import Concern, Sense, Sign

CONTENT = Path(__file__).parent.parent / "content"
SIGNS = TypeAdapter(dict[Concern, list[str]])


class WrittenSigns:
    """Read once. A sign that could never be found stops the process when it starts."""

    def __init__(self) -> None:
        self._signs = tuple(
            Sign(language, concern, phrase(written))
            for language in get_args(Language)
            for concern, all_of_it in SIGNS.validate_json(
                (CONTENT / f"signs.{language}.json").read_bytes()
            ).items()
            for written in all_of_it
        )

    def all(self) -> tuple[Sign, ...]:
        return self._signs


def written_sense() -> Sense:
    """Made by `apps/encoder/evaluation/danger`. Never by hand."""
    return TypeAdapter(Sense).validate_json((CONTENT / "sense.json").read_bytes())
