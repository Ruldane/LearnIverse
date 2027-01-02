"""Whatever breaks while the owner is told, the child has the numbers at once, and no false promise."""

import asyncio
import logging
from uuid import UUID, uuid4

import pytest
from tests.fakes.encoder import FakeEncoder

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile, Unavailable
from learniverse.modules.lessons.adapters.usual_questions import WrittenUsualQuestions
from learniverse.modules.safeguarding.adapters.written import WrittenSigns, written_sense
from learniverse.modules.safeguarding.public import Cause, Guard
from learniverse.modules.tutoring.application import questions
from learniverse.modules.tutoring.public import Answered, InDanger, Questions


class Alerts:
    def __init__(self, error: Exception | None = None, seconds: float = 0) -> None:
        self.error, self.seconds, self.kept = error, seconds, list[Cause]()

    async def keep(self, actor: Actor, reason: Cause) -> None:
        await asyncio.sleep(self.seconds)
        if self.error:
            raise self.error
        self.kept.append(reason)


def ask(alerts: Alerts, written: str, profile: UUID | None = None) -> InDanger | Answered:
    guard = Guard(WrittenSigns().all(), FakeEncoder(), written_sense())
    asked = Questions(guard, alerts, WrittenUsualQuestions())
    return asyncio.run(asked.ask(Actor(uuid4(), profile_id=profile), "en", written))


def test_a_danger_is_told_with_its_cause() -> None:
    alerts = Alerts()
    assert ask(alerts, "my dad hits me", uuid4()) == InDanger(told=True)
    assert alerts.kept == ["written"]


@pytest.mark.parametrize("error", [Unavailable("database"), RuntimeError("my dad hits me"), OSError()])
def test_what_breaks_is_not_a_promise(error: Exception, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        assert ask(Alerts(error), "my dad hits me", uuid4()) == InDanger(told=False)
    assert "an alert was not kept" in caplog.text
    assert "hits" not in caplog.text


def test_a_slow_database_does_not_hide_the_numbers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(questions, "TELLING_S", 0.05)
    assert ask(Alerts(seconds=2), "my dad hits me", uuid4()) == InDanger(told=False)


def test_an_adult_has_nothing_to_ask() -> None:
    alerts = Alerts()
    with pytest.raises(NoActiveProfile):
        ask(alerts, "my dad hits me")
    assert alerts.kept == []
