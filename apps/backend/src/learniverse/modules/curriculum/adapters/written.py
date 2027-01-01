"""Passages and grades from the files next to this module. See docs/adr/0031 and 0032."""

import json
from pathlib import Path
from typing import get_args

from pydantic import TypeAdapter, ValidationError

from learniverse.kernel.language import Language
from learniverse.modules.curriculum.domain import BadGrade, BadPassage, Grade, Passage

PASSAGES = Path(__file__).parent.parent / "content" / "passages.json"
PASSAGE = TypeAdapter(Passage)
GRADES = PASSAGES.with_name("grades.json")
GRADE = TypeAdapter(Grade)


class WrittenPassages:
    """Read once. A wrong entry stops the process when it starts."""

    def __init__(self, file: Path = PASSAGES) -> None:
        entries = json.loads(file.read_text(encoding="utf-8"))
        self._passages = [_passage(place, entry) for place, entry in enumerate(entries)]

    def all(self) -> list[Passage]:
        return self._passages


def _passage(place: int, entry: object) -> Passage:
    try:
        passage = PASSAGE.validate_python(entry)
    except ValidationError as wrong:
        raise BadPassage(f"entry {place}: {wrong}") from None
    # A field that we do not know would be lost in silence.
    if PASSAGE.dump_python(passage, mode="json") != entry:
        raise BadPassage(f"entry {place} has a field or a value that is not read as written")
    if set(passage.says) != set(get_args(Language)):
        raise BadPassage(f"entry {place} is not said in every language")
    return passage


class WrittenGrades:
    """Read once. A wrong entry stops the process when it starts."""

    def __init__(self, file: Path = GRADES) -> None:
        entries = json.loads(file.read_text(encoding="utf-8"))
        self._grades = [_grade(place, entry) for place, entry in enumerate(entries)]

    def all(self) -> list[Grade]:
        return self._grades


def _grade(place: int, entry: object) -> Grade:
    try:
        grade = GRADE.validate_python(entry)
    except ValidationError as wrong:
        raise BadGrade(f"entry {place}: {wrong}") from None
    if GRADE.dump_python(grade, mode="json") != entry:
        raise BadGrade(f"entry {place} has a field that is not read")
    return grade
