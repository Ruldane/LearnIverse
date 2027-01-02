"""Where official texts ask for a skill on one day, and the grades that an adult can choose."""

from dataclasses import dataclass
from datetime import date
from typing import Literal

from learniverse.kernel.language import Language
from learniverse.modules.curriculum.domain import (
    BadGrade,
    BadPassage,
    Passage,
    Relation,
    Skill,
    check,
    check_grade,
)
from learniverse.modules.curriculum.ports import Passages, WrittenList
from learniverse.modules.sources.public import SourceOnADay, Sources

# Not a `type` statement: it becomes a reference in the schema of a route.
Label = Literal["found", "verified", "to_look_at_again"]


@dataclass(frozen=True)
class AskedHere:
    """`grade` and `section` are in `language`, as the source writes them. `says` is in our words."""

    grade: str
    language: str
    relation: Relation
    section: str
    page: int | None
    url: str
    says: str
    label: Label
    source: SourceOnADay


@dataclass(frozen=True)
class Territory:
    """Both lists may be empty: what was read there says nothing of this skill."""

    jurisdiction: str
    passages: list[AskedHere]
    not_read: list[SourceOnADay]


class Programs:
    def __init__(self, passages: Passages, sources: Sources) -> None:
        """Raises `BadPassage` when a passage leads to nothing that was read."""
        self._passages = passages.all()
        self._sources = sources
        read = {source.id: source.read_on for source in sources.all()}
        places = set()
        for one in self._passages:
            check(one, read.get(one.source))
            places.add((one.skill, one.source, one.grade, one.section))
        if len(places) < len(self._passages):
            raise BadPassage("a passage is written twice")

    async def asking_for(self, skill: Skill, language: Language, day: date) -> list[Territory]:
        sources = {source.id: source for source in await self._sources.on(day)}
        found = [_asked(one, language, sources, day) for one in self._passages if one.skill == skill]
        return [
            Territory(
                jurisdiction=place,
                passages=[one for one in found if one.source.jurisdiction == place],
                not_read=[
                    source
                    for source in sources.values()
                    if source.jurisdiction == place and source.state == "not_read"
                ],
            )
            for place in dict.fromkeys(source.jurisdiction for source in sources.values())
        ]


def _asked(one: Passage, language: Language, sources: dict[str, SourceOnADay], day: date) -> AskedHere:
    source = sources[one.source]
    return AskedHere(
        grade=one.grade,
        language=one.language,
        relation=one.relation,
        section=one.section,
        page=one.page,
        url=one.url,
        says=one.says[language],
        label=_label(one, [source, *(sources[id] for id in source.depends_on)], day),
        source=source,
    )


def _label(one: Passage, texts: list[SourceOnADay], day: date) -> Label:
    """`texts` are the source and what it depends on: a guide proves nothing without its program."""
    states = {text.state for text in texts}
    moved = any(text.since_read and text.since_read.found != "same" for text in texts)
    ended = one.review is not None and one.review.until < day
    if ended or moved or states & {"out_of_date", "not_in_force_yet", "to_review_again"}:
        return "to_look_at_again"
    return "verified" if one.review and states == {"reviewed"} else "found"


@dataclass(frozen=True)
class GradeThere:
    """`name` is in `language`, as its school system writes it."""

    id: str
    jurisdiction: str
    language: str
    name: str


class Grades:
    def __init__(self, written: WrittenList, sources: Sources) -> None:
        """Raises `BadGrade` when a grade comes from nothing that was read."""
        known = {source.id: source for source in sources.all()}
        self._grades = []
        for one in written.all():
            source = known.get(one.source)
            check_grade(one, source.read_on if source else None)
            place = source.jurisdiction if source else ""
            self._grades.append(GradeThere(one.id, place, one.language, one.name))
        self._ids = {one.id for one in self._grades}
        names = {(one.jurisdiction, one.name) for one in self._grades}
        if min(len(self._ids), len(names)) < len(self._grades):
            raise BadGrade("a grade is written twice")

    def all(self) -> list[GradeThere]:
        return self._grades

    def has(self, id: str) -> bool:
        return id in self._ids
