"""The grades that an adult can choose, each in the words of a text that was opened."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from learniverse.modules.curriculum.adapters.written import WrittenGrades, WrittenPassages
from learniverse.modules.curriculum.domain import BadGrade
from learniverse.modules.curriculum.public import Grades
from learniverse.modules.learners.public import WITHOUT_GRADE
from learniverse.modules.sources.adapters.written import WrittenSources
from learniverse.modules.sources.public import Sources
from tests.fakes.registry import PROGRAM, UNREAD, FakeRegistry


def grade(**changes: object) -> dict[str, Any]:
    return {"id": "xx-owls", "source": PROGRAM, "language": "en", "name": "Class of the owls", **changes}


def grades(folder: Path, *written: dict[str, Any]) -> Grades:
    (folder / "grades.json").write_text(json.dumps(written), encoding="utf-8")
    return Grades(WrittenGrades(folder / "grades.json"), Sources(FakeRegistry()))


def test_a_grade_is_shown_with_its_territory(tmp_path: Path) -> None:
    made = grades(tmp_path, grade())
    [owls] = made.all()
    assert (owls.id, owls.jurisdiction, owls.language, owls.name) == (
        "xx-owls",
        "XX",
        "en",
        "Class of the owls",
    )
    assert made.has("xx-owls")
    assert not made.has("xx-foxes")


@pytest.mark.parametrize(
    "wrong",
    [
        {"source": UNREAD},
        {"source": "nowhere"},
        {"name": " "},
        {"language": "english"},
        {"id": "owls"},
        {"id": "xx-Owls of Ana"},
        {"id": "xx-" + "o" * 40},
        {"age": 7},
    ],
    ids=str,
)
def test_a_grade_that_cannot_be_trusted_stops_the_process(tmp_path: Path, wrong: dict[str, object]) -> None:
    with pytest.raises(BadGrade):
        grades(tmp_path, grade(**wrong))


@pytest.mark.parametrize("same", [{"name": "Class of the foxes"}, {"id": "xx-foxes"}], ids=str)
def test_two_grades_are_never_mixed(tmp_path: Path, same: dict[str, object]) -> None:
    with pytest.raises(BadGrade, match="twice"):
        grades(tmp_path, grade(), grade(**same))


class TestTheRealList:
    sources = Sources(WrittenSources())
    made = Grades(WrittenGrades(), sources)

    def test_it_holds_what_three_territories_name_and_nothing_of_the_one_that_nobody_opened(self) -> None:
        names: dict[str, list[str]] = {}
        for one in self.made.all():
            names.setdefault(one.jurisdiction, []).append(one.name)
        assert names == {
            "FR": ["CE1", "CE2", "CM1", "CM2"],
            "GB-ENG": [f"Year {year}" for year in range(1, 7)],
            "CA-BC": ["Mathematics K", *(f"Mathematics {grade}" for grade in range(1, 10))],
        }

    def test_each_passage_is_about_a_grade_that_can_be_chosen(self) -> None:
        places = {source.id: source.jurisdiction for source in self.sources.on(date(2027, 1, 1))}
        known = {(one.jurisdiction, one.name) for one in self.made.all()}
        assert {(places[one.source], one.grade) for one in WrittenPassages().all()} <= known

    def test_an_answer_without_a_grade_is_never_a_grade(self) -> None:
        assert not any(self.made.has(answer) for answer in WITHOUT_GRADE)
