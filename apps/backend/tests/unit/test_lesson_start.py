"""Which written path a child starts with: what an adult said, and what is remembered."""

from datetime import date
from typing import get_args

import pytest

from learniverse.modules.assessment.public import Memory
from learniverse.modules.learners.public import Pace
from learniverse.modules.tutoring.application.lessons import start_for

DAY = date(2027, 1, 4)
NOTHING, ONCE = None, Memory("found_once", 1, DAY)
AGAIN, STOPPED = Memory("still_there", 2, DAY), Memory("to_see_again", 0, DAY)
STRIPS, PIZZAS = "unit_fractions", "unit_fractions_in_pizzas"


@pytest.mark.parametrize(
    ("pace", "starts"),
    [
        (None, [STRIPS, STRIPS, PIZZAS, STRIPS]),
        ("steady", [STRIPS, STRIPS, PIZZAS, STRIPS]),
        ("rebuild", [STRIPS, STRIPS, STRIPS, STRIPS]),
        ("accelerate", [PIZZAS, PIZZAS, PIZZAS, STRIPS]),
    ],
)
def test_where_a_lesson_starts(pace: Pace | None, starts: list[str]) -> None:
    assert [start_for(pace, memory).path for memory in (NOTHING, ONCE, AGAIN, STOPPED)] == starts


def test_every_answer_of_an_adult_is_in_the_table() -> None:
    assert set(get_args(Pace.__value__)) == {"steady", "rebuild", "accelerate"}


@pytest.mark.parametrize(
    ("pace", "reasons"),
    [
        (None, ["usual", "usual", "found_again", "stopped"]),
        ("steady", ["said", "said", "found_again", "stopped"]),
        ("rebuild", ["said", "said", "said", "said"]),
        ("accelerate", ["said", "said", "said", "stopped"]),
    ],
)
def test_why_it_starts_there(pace: Pace | None, reasons: list[str]) -> None:
    """For an adult only. It names what decided, so a lesson that stopped comes before a challenge."""
    assert [start_for(pace, memory).because for memory in (NOTHING, ONCE, AGAIN, STOPPED)] == reasons
