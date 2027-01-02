"""The questions that can leave for a search engine, and what is kept of its answer."""

import asyncio
import json
from pathlib import Path
from typing import Any, get_args
from uuid import uuid4

import pytest

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.curriculum.adapters.written import WrittenGrades
from learniverse.modules.curriculum.public import Grades, Skill
from learniverse.modules.ingest.adapters.invented_engine import InventedEngine
from learniverse.modules.ingest.adapters.written_words import WORDS, WrittenWords
from learniverse.modules.ingest.domain.searches import BadWords, kept
from learniverse.modules.ingest.public import Candidate, Engine, NoSuchQuestion, SearchClosed, WebSearch
from learniverse.modules.sources.adapters.written import WrittenSources
from learniverse.modules.sources.public import Sources
from tests.fakes.engine import FakeEngine
from tests.fakes.registry import FakeLooks

GRADES = Grades(WrittenGrades(), Sources(WrittenSources(), FakeLooks()))
ANA = Actor(uuid4())
EXERCISES = "compare_unit_fractions.exercises."


class Desk:
    """Lets everything leave, and counts."""

    def __init__(self) -> None:
        self.counted = 0

    async def count(self, actor: Actor) -> None:
        self.counted += 1


def search(engine: Engine, desk: Desk | None = None, seconds: float = 5) -> WebSearch:
    return WebSearch(WrittenWords(), GRADES, desk or Desk(), engine, seconds)


def test_each_question_is_made_of_our_lists_only() -> None:
    written = json.loads(WORDS.read_text(encoding="utf-8"))
    questions = search(FakeEngine()).questions
    for one in questions:
        ours = [written["skills"][one.skill][one.language], written["kinds"][one.kind][one.language]]
        assert one.words == " ".join([*ours, *([one.grade] if one.grade else [])])
    assert len({one.id for one in questions}) == len(questions)
    assert len(questions) == len(get_args(Skill)) * 3 * (len(get_args(Language)) + len(GRADES.all()))


def test_a_class_is_searched_in_the_language_of_its_school() -> None:
    questions = {one.id: one for one in search(FakeEngine()).questions}
    ce1, any_class = questions[f"{EXERCISES}fr-ce1"], questions[f"{EXERCISES}en"]
    assert (ce1.words, ce1.language, ce1.grade, ce1.jurisdiction) == (
        "comparer des fractions unitaires exercices CE1",
        "fr",
        "CE1",
        "FR",
    )
    year_3 = questions[f"{EXERCISES}gb-eng-year-3"]
    assert (year_3.words, year_3.language) == ("compare unit fractions exercises Year 3", "en")
    assert (any_class.words, any_class.grade, any_class.jurisdiction) == (
        "compare unit fractions exercises",
        None,
        None,
    )


def test_the_engine_receives_the_words_of_the_question_and_nothing_else() -> None:
    engine, desk = FakeEngine(), Desk()
    found = asyncio.run(search(engine, desk).find(ANA, f"{EXERCISES}fr-ce1"))
    assert engine.asked == [("comparer des fractions unitaires exercices CE1", "fr")]
    assert (found.engine, found.words, found.candidates) == ("fake", engine.asked[0][0], engine.brings)
    assert desk.counted == 1


def test_what_the_engine_says_is_cleaned_before_it_is_told() -> None:
    engine = FakeEngine()
    engine.brings = [candidate(address="javascript:alert(1)"), candidate(title="Parts\n of a cake")]
    found = asyncio.run(search(engine).find(ANA, f"{EXERCISES}en"))
    assert found.candidates == [candidate(title="Parts of a cake")]


def test_when_the_desk_refuses_the_engine_hears_nothing() -> None:
    class Shut(Desk):
        async def count(self, actor: Actor) -> None:
            raise SearchClosed

    engine = FakeEngine()
    with pytest.raises(SearchClosed):
        asyncio.run(search(engine, Shut()).find(ANA, f"{EXERCISES}en"))
    assert engine.asked == []


@pytest.mark.parametrize(
    "typed",
    [
        "",
        "Leo",
        "compare unit fractions exercises",
        f"{EXERCISES}fr-ce1 Leo",
        f"{EXERCISES}FR-CE1",
        "https://school.example/leo",
    ],
)
def test_words_that_are_not_ours_never_leave(typed: str) -> None:
    engine, desk = FakeEngine(), Desk()
    with pytest.raises(NoSuchQuestion):
        asyncio.run(search(engine, desk).find(ANA, typed))
    assert (engine.asked, desk.counted) == ([], 0)


def test_an_engine_that_never_answers_is_not_waited_for() -> None:
    class Silent(FakeEngine):
        async def find(self, words: str, language: Language) -> list[Candidate]:
            await asyncio.sleep(60)
            return []

    with pytest.raises(Unavailable):
        asyncio.run(search(Silent(), seconds=0.01).find(ANA, f"{EXERCISES}en"))


def words(folder: Path, **changes: Any) -> WrittenWords:
    written = json.loads(WORDS.read_text(encoding="utf-8")) | changes
    (folder / "words.json").write_text(json.dumps(written), encoding="utf-8")
    return WrittenWords(folder / "words.json")


@pytest.mark.parametrize(
    "wrong",
    [
        {"skills": {}},
        {"skills": {"compare_unit_fractions": {"en": "compare"}}},
        {"skills": {"compare_unit_fractions": {"en": "compare", "fr": " "}}},
        {"skills": {"compare_unit_fractions": {"en": "compare", "fr": "a\nb"}}},
        {"skills": {"compare_unit_fractions": {"en": "compare", "fr": "comparer", "de": "x"}}},
        {"kinds": {"game": {"en": "game", "fr": "jeu"}}},
        {"names": {}},
    ],
    ids=str,
)
def test_a_list_that_is_not_whole_stops_the_process(tmp_path: Path, wrong: dict[str, Any]) -> None:
    assert words(tmp_path).all()
    with pytest.raises(BadWords):
        words(tmp_path, **wrong)


def candidate(**changes: str) -> Candidate:
    said = {"address": "https://maths.example/a", "title": "Parts", "extract": "Cut it."}
    return Candidate(**(said | changes))


@pytest.mark.parametrize(
    "address",
    [
        "javascript:alert(1)",
        "ftp://maths.example/a",
        "https://ana:secret@maths.example/a",
        " https://maths.example/a",
        "https://maths.example/a#part",
        "https://maths.example/" + "a" * 2000,
        "",
    ],
)
def test_an_address_that_we_would_not_open_is_not_shown(address: str) -> None:
    assert kept([candidate(address=address), candidate()]) == [candidate()]


def test_what_a_stranger_wrote_is_one_short_line() -> None:
    [one] = kept([candidate(title=" Parts\n of\u202e a  cake ", extract="word " * 200)])
    assert one.title == "Parts of a cake"
    assert len(one.extract) == 300
    assert one.extract.endswith("…")
    assert len(kept([candidate(title="a" * 900)])[0].title) == 200


def test_a_page_without_a_title_has_none_and_one_without_an_extract_stays() -> None:
    assert kept([candidate(title=" \n"), candidate(extract="\u202e")]) == [candidate(extract="")]


def test_ten_pages_at_most_and_each_one_once() -> None:
    many = [candidate(address=f"https://maths.example/{number}") for number in range(12)]
    again = candidate(address=many[0].address, title="The same page, lower")
    assert kept([*many, again]) == many[:10]
    assert kept([many[0], again]) == [many[0]], "as the engine said it first"


def test_the_invented_engine_says_that_it_is_invented_and_leads_nowhere() -> None:
    engine = InventedEngine()
    assert engine.name == "fixture"
    for language in get_args(Language):
        found = asyncio.run(engine.find("compare CE1", language))
        assert found == kept(found) != []
        assert all(one.address.startswith("https://search.invalid/") for one in found)
        assert all("compare CE1" in one.title for one in found)
    french, english = (asyncio.run(engine.find("x", language)) for language in ("fr", "en"))
    assert "inventée" in french[0].title
    assert "Invented" in english[0].title
