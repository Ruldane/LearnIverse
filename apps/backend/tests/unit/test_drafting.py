"""What the worker does for a job that writes a lesson."""

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from uuid import UUID

import pytest
from tests.fakes.provider import FakeProvider
from tests.unit.test_writer import EVERY, USAGE, Script, bad, good

from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.context.wanted import Wanted
from learniverse.ai.gateway.contracts import (
    Answer,
    Gateway,
    Order,
    OrderRefused,
    Outcome,
    Refused,
    Unavailable,
    Unknown,
)
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper
from learniverse.ai.writer.drafting import drafting
from learniverse.ai.writer.writing import Writer
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable as TryLater
from learniverse.modules.lessons.adapters.facts import WrittenFacts
from learniverse.modules.lessons.public import AgreedText, Asked, Kept
from learniverse.modules.operations.public import Job, JobRefused

JOB = Job(UUID(int=1), Actor(UUID(int=2), UUID(int=3)), "write_lesson", UUID(int=4), 1)
USUAL = Asked("fr", "steady", None)


@dataclass
class Desk:
    """The effect is what would be written."""

    asked: Asked | None
    opened: list[tuple[Actor, UUID, int]] = field(default_factory=list)
    # What is found after this number of openings.
    later: Asked | None = None
    before: int = 99

    async def open(self, actor: Actor, job_id: UUID, attempt: int) -> Asked | None:
        self.opened.append((actor, job_id, attempt))
        return self.later if len(self.opened) > self.before else self.asked

    def writing(self, job_id: UUID, kept: Kept, gone: Exception, taken_back: Exception) -> Kept:
        assert job_id == JOB.id
        return kept


@dataclass
class Accounts:
    gateway: Gateway
    steps: list[tuple[Job, str]] = field(default_factory=list)

    def step(self, job: Job, name: str) -> Gateway:
        self.steps.append((job, name))
        return self.gateway


class Says:
    def __init__(self, outcomes: Sequence[Outcome | str]) -> None:
        self.script = Script(*outcomes)
        self.step = self.script.step("")

    async def ask(self, order: Order) -> Answer:
        return await self.step.ask(order)


def run(
    gateway: Gateway, asked: Asked | None = USUAL, later: Asked | None = None, before: int = 99
) -> tuple[Kept, Accounts, Desk]:
    desk, accounts = Desk(asked, later=later, before=before), Accounts(gateway)

    async def worked() -> Kept:
        return await drafting(desk, WrittenFacts(), accounts, Writer())(JOB)

    return asyncio.run(worked()), accounts, desk


@pytest.mark.parametrize("want", EVERY)
def test_the_invented_provider_writes_a_lesson_that_code_accepts(want: Wanted) -> None:
    """In the language that was asked, for each choice of an adult."""
    gateway = Doorkeeper(FixtureProvider(), PURPOSES)
    kept, accounts, desk = run(gateway, Asked(want.language, want.pace, want.first_help))
    assert ("leçon" in kept.lesson.objective.casefold()) == (want.language == "fr")
    assert [one.evidence for one in kept.lesson.explanations] == [("fact:more-parts",)], (
        "a name, not a handle"
    )
    assert (kept.model, kept.prompt) == ("fixture/1", "writer/1.1.0")
    assert accounts.steps == [(JOB, "write")]
    assert desk.opened == [(JOB.actor, JOB.id, JOB.attempt)]


@pytest.mark.parametrize(("language", "word"), [("fr", "parts égales"), ("en", "equal parts")])
def test_the_facts_are_in_the_language_of_the_lesson(language: str, word: str) -> None:
    said = Says([Unknown()])
    with pytest.raises(JobRefused):
        run(said, Asked(language, "steady", None))
    [(_, order)] = said.script.asked
    assert word in " ".join(one.text for one in order.material)


def test_without_a_choice_it_is_the_middle() -> None:
    assert run(Doorkeeper(FixtureProvider(), PURPOSES), Asked("en", None, None))[0].lesson


def test_a_repair_has_its_own_receipt() -> None:
    _, accounts, _ = run(Says([bad(), good()]))
    assert accounts.steps == [(JOB, "write"), (JOB, "repair")]


@pytest.mark.parametrize(
    ("outcomes", "code"),
    [
        ([Refused(usage=USAGE)], "refused"),
        ([Unknown()], "unknown"),
        (['{"lesson": null}'], "needs_evidence"),
        ([bad(), bad()], "not_usable"),
    ],
)
def test_each_end_without_a_lesson_has_its_code(outcomes: list[Outcome | str], code: str) -> None:
    with pytest.raises(JobRefused) as refusal:
        run(Says(outcomes))
    assert refusal.value.code == code


@pytest.mark.parametrize("before", [[], [bad()]])
def test_a_model_that_is_away_is_asked_later(before: list[Outcome | str]) -> None:
    with pytest.raises(TryLater):
        run(Says([*before, Unavailable(reason="busy")]))


def test_a_draft_that_is_gone_asks_nobody() -> None:
    with pytest.raises(JobRefused) as refusal:
        run(Says([]), None)
    assert refusal.value.code == "draft_gone"


PAGES = (AgreedText(UUID(int=7), "Léa partage un gâteau."), AgreedText(UUID(int=8), "Une tarte."))
WITH_PAGES = replace(USUAL, pages=PAGES, recipient="fixture")


def test_the_pages_come_after_the_facts_for_their_recipient_only() -> None:
    said = Says([good()])
    _, _, desk = run(said, WITH_PAGES)
    [(_, order)] = said.script.asked
    assert [one.handle for one in order.material] == ["ev_1", "ev_2", "ev_3", "ev_4", "page_1", "page_2"]
    assert [one.text for one in order.material[4:]] == [one.text for one in PAGES]
    assert order.only_for == "fixture"
    assert len(desk.opened) == 2, "once to begin, once just before the order"


def test_without_pages_an_order_is_for_anybody_and_the_draft_is_opened_once() -> None:
    said = Says([good()])
    _, _, desk = run(said)
    assert said.script.asked[0][1].only_for is None
    assert len(desk.opened) == 1


@pytest.mark.parametrize("later", [replace(USUAL, pages=None), USUAL, None])
@pytest.mark.parametrize("before", [1, 2])
def test_a_page_that_is_taken_back_stops_the_next_order(later: Asked | None, before: int) -> None:
    said = Says([bad(), good()])
    with pytest.raises(JobRefused) as refusal:
        run(said, WITH_PAGES, later, before)
    assert refusal.value.code == "page_taken_back"
    assert len(said.script.asked) == before - 1


def test_a_page_that_was_taken_back_before_asks_nobody() -> None:
    with pytest.raises(JobRefused) as refusal:
        run(Says([]), replace(USUAL, pages=None))
    assert refusal.value.code == "page_taken_back"


def test_a_gateway_that_goes_to_somebody_else_sends_nothing() -> None:
    other = FakeProvider()
    with pytest.raises(JobRefused) as refusal:
        run(Doorkeeper(other, PURPOSES), WITH_PAGES)
    assert (refusal.value.code, other.received) == ("another_recipient", [])


def test_another_defect_of_an_order_is_still_a_defect() -> None:
    with pytest.raises(OrderRefused):
        run(Doorkeeper(FixtureProvider(), {}), WITH_PAGES)
