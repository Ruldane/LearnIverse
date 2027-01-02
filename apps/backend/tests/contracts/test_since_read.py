"""What a later look says of a source, and of the passages that rest on it."""

import asyncio
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from learniverse.modules.sources.adapters.written import WrittenSources
from learniverse.modules.sources.domain import Look, SinceRead, since_read, to_watch
from learniverse.modules.sources.public import Sources
from tests.contracts.test_programs import DAY, passage, programs
from tests.fakes.registry import GUIDE, PROGRAM, FakeLooks, FakeRegistry, source

READ, LATER = date(2026, 12, 20), date(2026, 12, 27)
DIGEST, OTHER = "a" * 64, "b" * 64
OPENED = source(PROGRAM, read_on=READ, sha256=DIGEST)


@pytest.mark.parametrize(
    ("look", "found"),
    [
        (None, None),
        (Look(LATER, DIGEST), "same"),
        (Look(LATER, OTHER), "changed"),
        (Look(LATER, None), "gone"),
        # Somebody opened it again on that day or later: what that person read is newer.
        (Look(READ, OTHER), None),
        (Look(date(2026, 12, 19), None), None),
    ],
)
def test_it_is_compared_with_what_was_read(look: Look | None, found: Any) -> None:
    expected = SinceRead(found, look.on) if look and found else None
    assert since_read(OPENED, look) == expected


def test_without_a_digest_nobody_says_that_it_is_the_same() -> None:
    assert since_read(source(PROGRAM, read_on=READ), Look(LATER, OTHER)) is None
    unread = source(PROGRAM, read_on=None, review=None)
    assert since_read(unread, Look(LATER, None)) is None


def test_each_source_is_told_with_its_own_look() -> None:
    registry = FakeRegistry(program={"sha256": DIGEST}, guide={"sha256": DIGEST})
    looks = FakeLooks({PROGRAM: Look(LATER, OTHER), "somebody-else": Look(LATER, None)})
    told = {one.id: one.since_read for one in asyncio.run(Sources(registry, looks).on(DAY))}
    assert told == {PROGRAM: SinceRead("changed", LATER), GUIDE: None, "yy-program": None}


@pytest.mark.parametrize(
    ("of", "sha256", "label"),
    [
        (PROGRAM, DIGEST, "verified"),
        (PROGRAM, OTHER, "to_look_at_again"),
        (PROGRAM, None, "to_look_at_again"),
        (GUIDE, OTHER, "verified"),
    ],
)
def test_a_passage_is_to_be_checked_again_when_its_source_moved(
    tmp_path: Path, of: str, sha256: str | None, label: str
) -> None:
    said = {"program": {"sha256": DIGEST}, "guide": {"sha256": DIGEST}}
    made = programs(tmp_path, passage(), looks={of: Look(LATER, sha256)}, **said)
    [asked] = asyncio.run(made.asking_for("compare_unit_fractions", "en", DAY))[0].passages
    assert asked.label == label


def test_a_guide_moves_with_the_program_that_it_explains(tmp_path: Path) -> None:
    made = programs(
        tmp_path,
        passage(source=GUIDE),
        looks={PROGRAM: Look(LATER, None)},
        program={"sha256": DIGEST},
    )
    [asked] = asyncio.run(made.asking_for("compare_unit_fractions", "en", DAY))[0].passages
    assert asked.label == "to_look_at_again"


def test_every_source_that_was_read_can_be_watched() -> None:
    """Each one has the digest of what was read. The two others refused to be opened."""
    watched = {one.id for one in WrittenSources().all() if to_watch(one)}
    assert watched == {"fr-fractions-guide-2025", "gb-eng-maths-2013", "ca-bc-maths-2016"}
