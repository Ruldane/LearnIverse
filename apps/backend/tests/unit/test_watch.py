"""The sources are looked at one after the other, slowly, and a failure changes nothing of what is known."""

import asyncio
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import pytest
from tests.fakes.registry import source

from learniverse.kernel.errors import Unavailable
from learniverse.modules.sources.domain import USES, Rights, Source, Use
from learniverse.modules.sources.public import Watch

DIGEST, OTHER = "a" * 64, "b" * 64
GUIDE = source("xx-guide", sha256=DIGEST, url="https://example.org/guide.pdf")


class Registered:
    def __init__(self, *sources: Source) -> None:
        self.sources = list(sources)

    def all(self) -> list[Source]:
        return self.sources


class Desk:
    """Gives each source once."""

    def __init__(self, problem: Exception | None = None) -> None:
        self.problem, self.asked = problem, list[list[str]]()
        self.given, self.kept = set[str](), dict[str, str | None]()

    async def next(self, ids: Sequence[str]) -> str | None:
        self.asked.append(list(ids))
        if problem := self.problem:
            self.problem = None
            raise problem
        found = next((id for id in ids if id not in self.given), None)
        if found:
            self.given.add(found)
        return found

    async def keep(self, id: str, sha256: str | None) -> None:
        self.kept[id] = sha256


class Lookout:
    def __init__(self, *answers: str | Exception | None) -> None:
        self.answers, self.seen = list(answers), list[str]()

    async def look(self, url: str) -> str | None:
        self.seen.append(url)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def watch(desk: Desk, lookout: Lookout, *sources: Source, idle: float = 0.0) -> Watch:
    return Watch(Registered(*(sources or (GUIDE,))), desk, lookout, idle=idle)


@pytest.mark.parametrize("found", [OTHER, None])
def test_what_was_found_is_kept_and_nothing_else_is(found: str | None) -> None:
    desk, lookout = Desk(), Lookout(found)
    one = watch(desk, lookout)
    assert asyncio.run(one.once())
    assert (lookout.seen, desk.kept) == ([GUIDE.url], {GUIDE.id: found})
    assert not asyncio.run(one.once())
    assert lookout.seen == [GUIDE.url]


def test_a_site_that_does_not_answer_changes_nothing(caplog: pytest.LogCaptureFixture) -> None:
    desk = Desk()
    assert asyncio.run(watch(desk, Lookout(Unavailable("fetcher: not_for_robots"))).once())
    assert desk.kept == {}
    assert caplog.messages == ["source xx-guide was not looked at: fetcher: not_for_robots"]


def refused(*uses: Use) -> Rights:
    return Rights({use: "refused" if use in uses else "unknown" for use in USES}, None, None, None)


@pytest.mark.parametrize(
    ("changes", "asked"),
    [
        ({}, True),
        ({"rights": refused("fetch")}, False),
        ({"rights": refused("store", "quote")}, True),
        # Nobody could open it, or nobody wrote what was read: there is nothing to compare with.
        ({"read_on": None, "sha256": None, "review": None}, False),
        ({"sha256": None}, False),
        ({"replaced_by": "xx-new"}, False),
    ],
)
def test_only_what_can_be_compared_and_may_be_asked_is(changes: dict[str, Any], asked: bool) -> None:
    desk, lookout = Desk(), Lookout(DIGEST)
    assert asyncio.run(watch(desk, lookout, replace(GUIDE, **changes)).once()) is asked
    assert desk.asked == [[GUIDE.id] if asked else []]
    assert bool(lookout.seen) is asked


def play(one: Watch, seconds: float) -> None:
    async def until() -> None:
        stop = asyncio.Event()
        loop = asyncio.create_task(one.run(stop))
        await asyncio.sleep(seconds)
        stop.set()
        await asyncio.wait_for(loop, 1)

    asyncio.run(until())


def test_it_waits_between_two_sources_even_when_both_are_due() -> None:
    second = replace(GUIDE, id="xx-second", url="https://example.org/second.pdf")
    slow = Lookout(DIGEST, DIGEST)
    play(watch(Desk(), slow, GUIDE, second, idle=30), 0.1)
    assert slow.seen == [GUIDE.url]
    quick = Lookout(DIGEST, DIGEST)
    play(watch(Desk(), quick, GUIDE, second, idle=0.01), 0.2)
    assert quick.seen == [GUIDE.url, second.url]


@pytest.mark.parametrize("problem", [Unavailable("database: gone"), RuntimeError("a defect")])
def test_a_failure_does_not_end_the_loop(problem: Exception, caplog: pytest.LogCaptureFixture) -> None:
    desk = Desk(problem)
    play(watch(desk, Lookout(DIGEST), idle=0.01), 0.2)
    assert desk.kept == {GUIDE.id: DIGEST}
    assert caplog.messages == [f"sources: {type(problem).__name__}"]
