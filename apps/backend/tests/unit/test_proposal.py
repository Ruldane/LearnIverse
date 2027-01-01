"""A change is proposed when what was done for days does not agree with what an adult wrote."""

from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from learniverse.modules.assessment.public import Finished
from learniverse.modules.learners.public import Pace, SavedBrief
from learniverse.modules.tutoring.public import Reasons, reasons_to_change

WRITTEN = date(2027, 1, 4)


def done(*days: int, reached: bool = True) -> list[Finished]:
    return [Finished(WRITTEN + timedelta(days=day), reached) for day in days]


def reasons(pace: Pace | None, lessons: Sequence[Finished]) -> Reasons | None:
    return reasons_to_change(pace, WRITTEN, lessons)


@pytest.mark.parametrize(
    ("pace", "lessons", "expected"),
    [
        ("rebuild", done(1, 3), Reasons("steady", "found_again", 2)),
        ("rebuild", done(1, 3, 10), Reasons("steady", "found_again", 3)),
        ("rebuild", done(0, 2, 4), Reasons("steady", "found_again", 2)),
        ("accelerate", done(1, 2, reached=False), Reasons("steady", "stopped", 2)),
        ("accelerate", done(1) + done(4, 4, 9, reached=False), Reasons("steady", "stopped", 2)),
    ],
)
def test_days_that_do_not_agree_are_a_reason(pace: Pace, lessons: list[Finished], expected: Reasons) -> None:
    assert reasons(pace, lessons) == expected


@pytest.mark.parametrize(
    ("pace", "lessons"),
    [
        ("rebuild", []),
        ("rebuild", done(1)),
        # Too early to show that it stays, or stopped since.
        ("rebuild", done(1, 2)),
        ("rebuild", done(1, 3) + done(4, reached=False)),
        ("rebuild", done(1, 2, 3, reached=False)),
        # The adult knew it: it was done before they wrote, or on the same day.
        ("rebuild", done(-9, -5, 0)),
        ("rebuild", done(-5, 0, 2)),
        ("accelerate", done(-2, 0, 1, reached=False)),
        # One day is one day, however many lessons it has.
        ("accelerate", done(1, 1, 1, reached=False)),
        ("accelerate", done(1, 2, reached=False) + done(3)),
        ("accelerate", done(1, reached=False) + done(2) + done(3, reached=False)),
        ("accelerate", done(1, 3, 10)),
        ("steady", done(1, 3, 10)),
        ("steady", done(1, 2, 3, reached=False)),
        (None, done(1, 3, 10)),
        (None, done(1, 2, 3, reached=False)),
    ],
)
def test_otherwise_nothing_is_proposed(pace: Pace | None, lessons: list[Finished]) -> None:
    assert reasons(pace, lessons) is None


def test_the_version_of_what_is_written_says_when() -> None:
    late = datetime(2027, 1, 4, 23, 59, 59, tzinfo=UTC)
    version = UUID(int=int(late.timestamp() * 1000) << 80 | 7 << 76 | 2 << 62)
    assert version.version == 7
    brief = SavedBrief("mathematics", "steady", "question", 15, None, False, version, True, [])
    assert brief.written_on == WRITTEN
