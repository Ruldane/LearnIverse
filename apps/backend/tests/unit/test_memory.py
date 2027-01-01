"""What is remembered of a skill: days apart, never the number of tries."""

from datetime import date, timedelta
from typing import get_args

import pytest

from learniverse.modules.assessment.public import WAITS, Finished, Memory, remembered
from learniverse.modules.curriculum.public import Skill
from learniverse.modules.tutoring.public import PractisedSkill

MONDAY = date(2027, 1, 4)


def on(day: int, *, reached: bool = True) -> Finished:
    return Finished(MONDAY + timedelta(days=day), reached)


def after(*lessons: Finished) -> tuple[str, int, int]:
    memory = remembered(lessons)
    assert memory
    return memory.state, memory.days, (memory.again_on - MONDAY).days


def test_nothing_finished_is_nothing_remembered() -> None:
    assert remembered([]) is None


def test_found_once_says_when_to_look_again() -> None:
    assert remembered([on(0)]) == Memory("found_once", 1, MONDAY + timedelta(days=2))


@pytest.mark.parametrize("again", [[0], [0, 0, 0, 0], [1], [0, 1, 1]])
def test_doing_it_again_too_early_proves_nothing_more(again: list[int]) -> None:
    assert after(on(0), *map(on, again)) == ("found_once", 1, 2)


@pytest.mark.parametrize("later", [2, 3, 40])
def test_found_again_after_the_wait_counts_from_that_day(later: int) -> None:
    assert after(on(0), on(later)) == ("still_there", 2, later + 7)


def test_each_wait_is_longer_and_the_last_one_stays() -> None:
    day, lessons = 0, [on(0)]
    for count, wait in enumerate([*WAITS, WAITS[-1], WAITS[-1]], start=1):
        assert after(*lessons) == ("still_there" if count > 1 else "found_once", count, day + wait)
        day += wait
        lessons.append(on(day))
    assert list(WAITS) == sorted(set(WAITS))


def test_a_lesson_that_stopped_starts_the_count_again() -> None:
    assert after(on(0), on(2), on(5, reached=False)) == ("to_see_again", 0, 6)
    assert after(on(0, reached=False)) == ("to_see_again", 0, 1)


def test_found_after_a_difficulty_counts_one_even_on_the_same_day() -> None:
    assert after(on(0), on(2), on(5, reached=False), on(5)) == ("found_once", 1, 7)


def test_a_skill_has_the_name_that_the_programs_use() -> None:
    assert get_args(PractisedSkill.__annotations__["skill"]) == get_args(Skill)
