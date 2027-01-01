"""How a page is cut. Here a word counts for one."""

import pytest

from encoder.passages import Passage, cut


def size(text: str) -> int:
    return len(text.split())


def letters(text: str) -> int:
    """A language without spaces: each letter counts."""
    return len(text)


def test_lines_stay_together_until_the_passage_is_full() -> None:
    lines = ["a b c", "d e", "f g", "h"]
    assert cut(lines, size, most=5) == [Passage(0, 1, "a b c\nd e"), Passage(2, 3, "f g\nh")]


@pytest.mark.parametrize("lines", [[], [""], ["  ", "\t", ""]])
def test_nothing_gives_nothing(lines: list[str]) -> None:
    assert cut(lines, size, most=5) == []


def test_an_empty_line_belongs_to_no_passage_and_keeps_its_number() -> None:
    lines = ["", "a b c", "", "d e", " ", "f", ""]
    assert cut(lines, size, most=5) == [Passage(1, 3, "a b c\nd e"), Passage(5, 5, "f")]


def test_a_line_that_is_too_long_is_cut_between_two_words() -> None:
    lines = ["x", " ".join("abcdefg"), "y"]
    found = cut(lines, size, most=3)
    assert all(size(passage.text) <= 3 for passage in found)
    assert " ".join(passage.text for passage in found).split() == ["x", *"abcdefg", "y"]
    assert [(passage.first, passage.last) for passage in found if "a" in passage.text] == [(1, 1)]


def test_a_line_without_spaces_is_cut_too() -> None:
    found = cut(["abcdefgh" * 4], letters, most=5)
    assert "".join(passage.text for passage in found) == "abcdefgh" * 4
    assert all(len(passage.text) <= 5 for passage in found)


def test_one_letter_that_counts_for_too_much_is_kept_whole() -> None:
    assert cut(["a"], lambda _: 9, most=5) == [Passage(0, 0, "a")]
