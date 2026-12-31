"""The evaluator of fractions, alone. A wrong correction would be worse than none."""

from fractions import Fraction
from itertools import permutations

import pytest

from learniverse.modules.labs.public import MOST_PARTS, NotAQuestion, longer_part


@pytest.mark.parametrize(("first", "second", "longer"), [(3, 6, "first"), (8, 4, "second"), (2, 12, "first")])
def test_fewer_parts_make_longer_ones(first: int, second: int, longer: str) -> None:
    assert longer_part(first, second) == longer


def test_every_possible_question_agrees_with_exact_fractions() -> None:
    for first, second in permutations(range(2, MOST_PARTS + 1), 2):
        exact = "first" if Fraction(1, first) > Fraction(1, second) else "second"
        assert longer_part(first, second) == exact


@pytest.mark.parametrize("wrong", [0, 1, -3, MOST_PARTS + 1, True, 2.5, "3", None])
def test_what_cannot_be_drawn_is_not_a_question(wrong: object) -> None:
    for pair in ((wrong, 4), (4, wrong)):
        with pytest.raises(NotAQuestion):
            longer_part(*pair)


def test_two_equal_parts_are_not_a_question() -> None:
    with pytest.raises(NotAQuestion):
        longer_part(5, 5)
