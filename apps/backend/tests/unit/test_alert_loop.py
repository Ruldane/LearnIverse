"""An alert leaves once, and is never given up."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.safeguarding.public import Alert, AlertSender

ALERT = Alert(uuid4(), datetime(2027, 1, 1, 17, 45, tzinfo=UTC), 1)


class OneAlert:
    def __init__(self, *waiting: Alert | Exception) -> None:
        self.waiting, self.sent = list(waiting), list[UUID]()

    async def next(self) -> Alert | None:
        found = self.waiting.pop(0) if self.waiting else None
        if isinstance(found, Exception):
            raise found
        return found

    async def left(self, alert_id: UUID) -> None:
        self.sent.append(alert_id)


class Box:
    def __init__(self, problem: Exception | None = None) -> None:
        self.problem, self.posted = problem, list[Alert]()

    async def post(self, alert: Alert) -> None:
        if self.problem:
            raise self.problem
        self.posted.append(alert)


def test_an_alert_is_marked_after_its_mail_left() -> None:
    desk, box = OneAlert(ALERT), Box()
    assert asyncio.run(AlertSender(desk, box).once())
    assert (box.posted, desk.sent) == ([ALERT], [ALERT.id])
    assert not asyncio.run(AlertSender(desk, box).once())


def test_an_alert_that_did_not_leave_stays_and_is_said_aloud(caplog: pytest.LogCaptureFixture) -> None:
    desk = OneAlert(ALERT)
    assert asyncio.run(AlertSender(desk, Box(Unavailable("mail: refused"))).once())
    assert desk.sent == []
    assert [(one.levelname, one.getMessage()) for one in caplog.records] == [
        ("ERROR", f"alert {ALERT.id} did not leave, try 1: mail: refused")
    ]


@pytest.mark.parametrize("problem", [Unavailable("database: gone"), RuntimeError("a defect")])
def test_a_failure_does_not_end_the_loop(problem: Exception) -> None:
    desk, box = OneAlert(problem, ALERT), Box()

    async def play() -> None:
        stop = asyncio.Event()
        running = asyncio.create_task(AlertSender(desk, box, idle=0.01).run(stop))
        async with asyncio.timeout(2):
            while not desk.sent:
                await asyncio.sleep(0.01)
            stop.set()
            await running

    asyncio.run(play())
    assert desk.sent == [ALERT.id]
