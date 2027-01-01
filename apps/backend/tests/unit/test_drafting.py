"""What the worker does for a job that writes a lesson."""

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass, field
from uuid import UUID

import pytest
from tests.unit.test_writer import EVERY, USAGE, Script, bad, good

from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.context.wanted import Wanted
from learniverse.ai.gateway.contracts import Answer, Gateway, Order, Outcome, Refused, Unavailable, Unknown
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper
from learniverse.ai.writer.drafting import drafting
from learniverse.ai.writer.writing import Writer
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable as TryLater
from learniverse.modules.lessons.adapters.facts import WrittenFacts
from learniverse.modules.lessons.public import Asked, Kept
from learniverse.modules.operations.public import Job, JobRefused

JOB = Job(UUID(int=1), Actor(UUID(int=2), UUID(int=3)), "write_lesson", UUID(int=4), 1)
USUAL = Asked("fr", "steady", None)


@dataclass
class Desk:
    """The effect is what would be written."""

    asked: Asked | None
    opened: list[tuple[Actor, UUID, int]] = field(default_factory=list)

    async def open(self, actor: Actor, job_id: UUID, attempt: int) -> Asked | None:
        self.opened.append((actor, job_id, attempt))
        return self.asked

    def writing(self, job_id: UUID, kept: Kept, gone: Exception) -> Kept:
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


def run(gateway: Gateway, asked: Asked | None = USUAL) -> tuple[Kept, Accounts, Desk]:
    desk, accounts = Desk(asked), Accounts(gateway)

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
    assert (kept.model, kept.prompt) == ("fixture/1", "writer/1.0.0")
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
