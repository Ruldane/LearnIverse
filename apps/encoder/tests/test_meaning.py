"""The real model on the invented pages of school. See docs/adr/0034-a-local-model-chosen-by-measure.md."""

import json
from math import sqrt
from pathlib import Path

import pytest
from evaluation.measure import LANGUAGES, Result, measure

from encoder.model import NUMBERS, Model

# What was measured, less two: another processor changes a few ranks. A change of the model has to reach them.
FIRST_THREE = {"en": 22, "fr": 19, "es": 18, "ar": 12}
KNOWN = json.loads((Path(__file__).parent / "known.json").read_text(encoding="utf-8"))


def close(one: list[float], other: list[float]) -> float:
    return sum(a * b for a, b in zip(one, other, strict=True))


@pytest.fixture(scope="module")
def results(model: Model) -> dict[str, Result]:
    return measure(model)


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_page_is_found_by_other_words(results: dict[str, Result], language: str) -> None:
    assert results[language].first_three >= FIRST_THREE[language], results[language]


def test_a_note_does_not_say_that_nothing_answers(results: dict[str, Result]) -> None:
    """The reason why what is found is only proposed. The day this fails, the page may say more."""
    for result in results.values():
        assert result.best_without_answer > result.median_right * 0.8, result


def test_numbers_have_one_length_and_one_direction(model: Model) -> None:
    for numbers in (model.question("partager une tarte"), model.passage("Un gâteau."), model.passage("?")):
        assert len(numbers) == NUMBERS
        assert sqrt(close(numbers, numbers)) == pytest.approx(1, abs=1e-4)


def test_the_same_text_gives_the_same_numbers(model: Model) -> None:
    first = model.passage("Un gâteau.")
    model.passage("Une page beaucoup plus longue. " * 30)
    assert model.passage("Un gâteau.") == first


def test_a_question_is_not_a_passage(model: Model) -> None:
    """The model was taught with a mark before each question."""
    assert close(model.question("Un gâteau."), model.passage("Un gâteau.")) < 0.99


def test_the_end_of_an_endless_question_is_not_read(model: Model) -> None:
    assert model.question("un gâteau " * 400) == model.question("un gâteau " * 900)


def test_these_are_the_numbers_of_this_space(model: Model) -> None:
    """Numbers that are kept stay comparable on another computer, and after an update of a library."""
    assert KNOWN["space"] == model.space
    assert close(model.passage(KNOWN["text"]), KNOWN["passage"]) > 0.98


def test_the_size_counts_what_the_model_reads(model: Model) -> None:
    assert model.size("") == 0
    assert 3 <= model.size("partager une tarte") <= 6
    assert model.size("一二三四五六七八九十" * 10) > 30
