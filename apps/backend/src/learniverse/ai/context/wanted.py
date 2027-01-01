"""What a lesson has to be, from closed choices only. See ADR 0044."""

from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import TypeAdapter

from learniverse.kernel.language import Language
from learniverse.modules.learners.public import FirstHelp, Pace


@dataclass(frozen=True)
class Prompt:
    """Written by us, with its version. What it asks for never depends on a child."""

    name: str
    purpose: str
    instructions: str
    most_output_tokens: int


@dataclass(frozen=True)
class Wanted:
    """No place for a child, a family, a grade or a word of an adult. A new field breaks a test."""

    language: Language
    pace: Pace
    first_help: FirstHelp | None


CHOICES = TypeAdapter(Wanted)


def wanted(language: str, pace: str | None, first_help: str | None) -> Wanted:
    """From what was kept when somebody asked. Raise `ValueError` for a word that is not a choice."""
    return CHOICES.validate_python({"language": language, "pace": pace or "steady", "first_help": first_help})


# About the explanations, never about who reads them: a model could repeat it to the child.
LANGUAGES: Mapping[Language, str] = {
    "fr": "Write in French, with the words of a child. Say `tu`.",
    "en": "Write in English, with the words of a child.",
}
PACES: Mapping[Pace, str] = {
    "rebuild": "Write three explanations. Start with what equal parts are, and add one idea at a time.",
    "steady": "Write two explanations, each one on a single idea.",
    "accelerate": "Write one explanation, on the idea that decides the answers. The questions do the rest.",
}
FIRST_HELPS: Mapping[FirstHelp, str] = {
    "question": "Open the first explanation with a question that makes the reader think.",
    "example": "Open the first explanation with something from everyday life that is shared in equal parts.",
    "picture": "Open the first explanation with something to imagine or to draw.",
}


def asked(want: Wanted) -> str:
    lines = [LANGUAGES[want.language], PACES[want.pace]]
    if want.first_help:
        lines.append(FIRST_HELPS[want.first_help])
    return "\n".join(lines)
