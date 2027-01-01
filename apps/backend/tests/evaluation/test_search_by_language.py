"""Invented pages that a person finds, with the real model and database. See docs/ai/evaluation.md."""

from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection
from tests.evaluation.orders import FUSION, MEANING, SHOWN, TODAY, WORDS, orders, whose
from tests.evaluation.school import KINDS, LANGUAGES, School, keep, open_school
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import visit
from tests.integration.conftest import connect, empty_database, url
from tests.integration.test_meaning import told

from learniverse.adapters.postgres.migrations import upgrade
from learniverse.modules.retrieval.adapters.encoder import HttpEncoder

ENCODER = HttpEncoder("http://127.0.0.1:8000")
WAYS = (WORDS, MEANING, TODAY, FUSION)
# Of 24 pages for each kind, in the order of KINDS. One page less stops the check.
# What an older processor finds: a recent one finds one page more in French and in Arabic.
RECORDED = {"en": (24, 24, 24), "fr": (24, 24, 20), "es": (24, 24, 20), "ar": (24, 24, 13)}


@dataclass
class Measure:
    """`seen` and `first` count the right page, for a way, a language and a kind."""

    browser: TestClient
    connection: Connection
    database: str
    schools: list[School] = field(default_factory=list)
    answers: list[tuple[School, str, dict[str, Any]]] = field(default_factory=list)
    seen: Counter[tuple[str, str, str]] = field(default_factory=Counter)
    first: Counter[tuple[str, str, str]] = field(default_factory=Counter)
    differences: list[str] = field(default_factory=list)


def shown(answer: dict[str, Any]) -> list[int]:
    return [page["page"] for page in answer["found"][:SHOWN] + answer["perhaps"]]


@pytest.fixture(scope="module")
def measure() -> Iterator[Measure]:
    provider = FakeProvider()
    with empty_database() as database:
        upgrade(connect("learniverse_owner", database))
        app = visit(url("learniverse_app", database), provider, encoder=ENCODER)
        with app as browser, connect("postgres", database).connect() as connection:
            measure = Measure(browser, connection, database)
            measure.schools = open_school(browser, provider, database, ENCODER)
            for school in measure.schools:
                _ask(measure, school)
            yield measure


def _ask(measure: Measure, school: School) -> None:
    for kind in KINDS:
        for right, words in enumerate(school.asked[kind]):
            answer = told(measure.browser, school.documents, words)
            measure.answers.append((school, words, answer))
            ways = orders(measure.connection, ENCODER, school.document, words)
            if shown(answer) != ways[TODAY]:
                measure.differences.append(words)
            for way, pages in {**ways, TODAY: shown(answer)}.items():
                measure.seen[way, school.language, kind] += right in pages
                measure.first[way, school.language, kind] += pages[:1] == [right]
    for words in school.nothing:
        measure.answers.append((school, words, told(measure.browser, school.documents, words)))


def test_the_real_search_is_what_is_measured(measure: Measure) -> None:
    assert measure.differences == []
    assert all(answer["by_meaning"] and not answer["not_yet"] for _, _, answer in measure.answers)
    _print(measure)


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_language_finds_less_than_recorded(measure: Measure, language: str) -> None:
    now = tuple(measure.seen[TODAY, language, kind] for kind in KINDS)
    assert all(one >= before for one, before in zip(now, RECORDED[language], strict=True)), now


def test_no_answer_holds_a_page_of_somebody_else(measure: Measure) -> None:
    assert len(measure.answers) == 4 * (3 * 24 + 5)
    for school, words, answer in measure.answers:
        owners = {page["document_id"] for page in answer["found"] + answer["perhaps"]}
        assert owners <= {school.document}, words


def test_without_rights_others_would_be_in_the_answers(measure: Measure) -> None:
    """So the test above says something: the same page, in another language, is often among the closest."""
    for school in measure.schools:
        closest = [whose(measure.connection, ENCODER, words) for words in school.asked["question"]]
        assert sum(owners != {school.document} for owners in closest) > len(closest) / 2, school.language


NAMES = (
    *("Anselme", "Basile", "Clotilde", "Doriane", "Edgar", "Fantine", "Gaspard", "Honorine", "Ismael"),
    *("Joachim", "Kelig", "Ludivine", "Maxence", "Nolwenn", "Octave", "Perrine", "Quentin", "Rosalie"),
    *("Sidonie", "Thibault", "Ulysse", "Violette", "Wilfried", "Xavier", "Yvonne", "Zephyrin"),
)


def _numbers(school: School) -> tuple[list[list[str]], list[str]]:
    """Sheets that differ by their number only."""
    numbers = range(1, 61)
    return [[f"Exercice {n}.", "Pose et calcule les additions."] for n in numbers], [
        f"exercice {n}" for n in numbers
    ]


def _names(school: School) -> tuple[list[list[str]], list[str]]:
    """Full sheets, where a first name is said once, in the middle."""
    texts = [line for page in school.texts for line in page]
    sheets = [
        [
            *(texts[(at * 7 + n) % len(texts)] for n in range(8)),
            f"{name} lit la consigne.",
            *(texts[(at * 5 + n * 3) % len(texts)] for n in range(8)),
        ]
        for at, name in enumerate(NAMES)
    ]
    return sheets, [*NAMES]


@pytest.mark.parametrize("sheets", [_numbers, _names])
def test_what_the_words_add(
    measure: Measure, sheets: Callable[[School], tuple[list[list[str]], list[str]]]
) -> None:
    french = measure.schools[LANGUAGES.index("fr")]
    pages, questions = sheets(french)
    child = keep(measure.browser, measure.database, french, ENCODER, sheets.__name__, pages)
    measure.connection.rollback()
    found: Counter[str] = Counter()
    for right, words in enumerate(questions):
        found["search"] += shown(told(measure.browser, child.documents, words))[:1] == [right]
        ways = orders(measure.connection, ENCODER, child.document, words)
        found[MEANING] += right in ways[MEANING]
        found["first"] += ways[MEANING][0] == right
    print(f"\n{sheets.__name__}, {len(pages)} sheets: {dict(found)}")
    assert found["search"] == len(pages)


def _print(measure: Measure) -> None:
    print(f"\n{'seen / first, of 24':26}" + "".join(f"{name:^27}" for name in LANGUAGES) + "all")
    print(" " * 26 + "".join(f"{kind[:8]:>9}" for _ in LANGUAGES for kind in KINDS))
    for way in WAYS:
        cells = [
            f"{measure.seen[way, name, kind]}/{measure.first[way, name, kind]}"
            for name in LANGUAGES
            for kind in KINDS
        ]
        everything = sum(count for key, count in measure.seen.items() if key[0] == way)
        print(f"{way:26}" + "".join(f"{cell:>9}" for cell in cells) + f"  {everything}")
