"""Where official texts ask for a skill, and when that may be called verified."""

import asyncio
import json
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any, Final

import pytest

from learniverse.kernel.language import Language
from learniverse.modules.curriculum.adapters.written import WrittenPassages
from learniverse.modules.curriculum.domain import BadPassage
from learniverse.modules.curriculum.public import Programs, Territory
from learniverse.modules.sources.adapters.written import WrittenSources
from learniverse.modules.sources.domain import Look
from learniverse.modules.sources.public import Sources
from tests.fakes.registry import GUIDE, PROGRAM, REVIEW, UNREAD, FakeLooks, FakeRegistry

DAY = date(2027, 1, 1)
SKILL: Final = "compare_unit_fractions"
LANGUAGES: tuple[Language, ...] = ("en", "fr")
SEEN = {"by": "B. Teacher", "on": "2026-12-20", "until": "2027-06-01"}


def passage(**changes: object) -> dict[str, Any]:
    return {
        "skill": SKILL,
        "source": PROGRAM,
        "language": "en",
        "grade": "Class of the owls",
        "relation": "exact",
        "section": "Fractions",
        "page": None,
        "url": "https://example.org/program",
        "says": {"en": "Compare two pieces.", "fr": "Comparer deux morceaux."},
        "review": SEEN,
        **changes,
    }


def programs(
    folder: Path,
    *passages: dict[str, Any],
    looks: dict[str, Look] | None = None,
    **registry: dict[str, Any],
) -> Programs:
    (folder / "passages.json").write_text(json.dumps(passages), encoding="utf-8")
    return Programs(
        WrittenPassages(folder / "passages.json"), Sources(FakeRegistry(**registry), FakeLooks(looks))
    )


def asked(made: Programs, language: Language = "en", day: date = DAY) -> list[Territory]:
    return asyncio.run(made.asking_for(SKILL, language, day))


def label(made: Programs, day: date = DAY) -> str:
    return asked(made, day=day)[0].passages[0].label


@pytest.mark.parametrize(
    ("of_the_passage", "registry", "expected"),
    [
        ({}, {}, "verified"),
        ({"review": None}, {}, "found"),
        ({}, {"program": {"review": None}}, "found"),
        ({"review": {**SEEN, "until": "2027-01-01"}}, {}, "verified"),
        ({"review": {**SEEN, "until": "2026-12-31"}}, {}, "to_look_at_again"),
        ({"review": None}, {"program": {"applies_until": date(2026, 12, 31)}}, "to_look_at_again"),
        ({}, {"program": {"applies_from": date(2027, 9, 1)}}, "to_look_at_again"),
        ({}, {"program": {"replaced_by": GUIDE}}, "to_look_at_again"),
        ({}, {"program": {"review": replace(REVIEW, until=date(2026, 12, 31))}}, "to_look_at_again"),
        ({"source": GUIDE}, {}, "verified"),
        ({"source": GUIDE}, {"program": {"review": None}}, "found"),
        ({"source": GUIDE}, {"program": {"read_on": None, "review": None}}, "found"),
        ({"source": GUIDE}, {"program": {"replaced_by": GUIDE}}, "to_look_at_again"),
        ({"source": GUIDE}, {"guide": {"review": None}}, "found"),
    ],
)
def test_verified_needs_every_review(
    tmp_path: Path, of_the_passage: dict[str, object], registry: dict[str, Any], expected: str
) -> None:
    assert label(programs(tmp_path, passage(**of_the_passage), **registry)) == expected


def test_a_review_ends_while_the_process_runs(tmp_path: Path) -> None:
    made = programs(tmp_path, passage())
    assert (label(made, REVIEW.until), label(made, date(2027, 6, 2))) == ("verified", "to_look_at_again")


def test_every_territory_is_there_even_when_nothing_was_found(tmp_path: Path) -> None:
    first, second = asked(programs(tmp_path))
    assert (first.jurisdiction, first.passages, first.not_read) == ("XX", [], [])
    assert (second.jurisdiction, second.passages) == ("YY", [])
    assert [source.id for source in second.not_read] == [UNREAD]


def test_each_language_has_its_own_sentence(tmp_path: Path) -> None:
    made = programs(tmp_path, passage())
    said = [asked(made, language)[0].passages[0].says for language in LANGUAGES]
    assert said == ["Compare two pieces.", "Comparer deux morceaux."]


@pytest.mark.parametrize(
    "wrong",
    [
        {"source": "nobody"},
        {"source": UNREAD},
        {"skill": "fly"},
        {"relation": "same_age"},
        {"grade": " "},
        {"section": " "},
        {"language": "English"},
        {"page": 0},
        {"url": "http://example.org"},
        {"says": {"en": "Compare two pieces."}},
        {"says": {"en": "Compare two pieces.", "fr": " "}},
        {"review": {**SEEN, "by": " "}},
        {"review": {**SEEN, "until": "2026-12-19"}},
        {"review": {**SEEN, "on": "2026-12-19"}},
        {"note": "something more"},
    ],
    ids=lambda wrong: "-".join(wrong),
)
def test_a_passage_that_breaks_a_rule_stops_the_process(tmp_path: Path, wrong: dict[str, object]) -> None:
    with pytest.raises(BadPassage):
        programs(tmp_path, passage(**wrong))


def test_a_passage_is_written_once(tmp_path: Path) -> None:
    with pytest.raises(BadPassage):
        programs(tmp_path, passage(), passage(relation="related"))


def test_what_the_application_says_today() -> None:
    made = asked(Programs(WrittenPassages(), Sources(WrittenSources(), FakeLooks())))
    assert {one.jurisdiction: [(each.grade, each.relation) for each in one.passages] for one in made} == {
        "FR": [("CE1", "broader")],
        "GB-ENG": [("Year 3", "broader")],
        "CA-BC": [("Mathematics 3", "related"), ("Mathematics 4", "related")],
        "US-CA": [],
    }
    # Changes only when a named and qualified person has reviewed a passage and its source.
    assert {each.label for one in made for each in one.passages} == {"found"}
    assert [source.id for one in made for source in one.not_read] == [
        "fr-maths-cycle-2-2024",
        "us-ca-maths-3-nf-3-d",
    ]
