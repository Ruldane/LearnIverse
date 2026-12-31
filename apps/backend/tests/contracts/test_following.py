"""The stream of a job, without a database: what is sent, when it ends, and who stops receiving."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.modules.operations.public import JobEvent, JobNews
from learniverse.transports.http import errors, jobs

JOB = UUID(int=7)
EVENTS = f"/jobs/{JOB}/events"
LEO = Actor(UUID(int=1), UUID(int=2), UUID(int=3))
NOON = datetime(2026, 12, 31, 12, tzinfo=UTC)


def event(number: int, state: str = "running") -> JobEvent:
    return JobEvent(number, state, 1, None, NOON)


def news(*events: JobEvent, finished: bool = False) -> JobNews:
    return JobNews(finished, events)


type Answer = JobNews | Exception | None


class House:
    """One signed-in child, and what the database says each time it is asked."""

    def __init__(self, *answers: Answer) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[Actor, UUID, int]] = []
        self.person: Actor | None = LEO
        self.after_each: Callable[[], None] = lambda: None

    async def actor_of(self, _: str) -> Actor | None:
        return self.person

    async def since(self, actor: Actor, job: UUID, number: int) -> JobNews | None:
        self.asked.append((actor, job, number))
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        self.after_each()
        if isinstance(answer, Exception):
            raise answer
        return answer

    def get(self, *seen: str) -> tuple[int, str]:
        app = FastAPI()
        errors.install(app)
        app.include_router(jobs.create_router(self, self))
        headers = {"Last-Event-ID": seen[0]} if seen else {}
        answer = TestClient(app).get(EVENTS, headers=headers)
        return answer.status_code, answer.text


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jobs, "PAUSE_S", 0.001)
    monkeypatch.setattr(jobs, "LIFE_S", 5.0)


def numbers(text: str) -> list[int]:
    return [int(line.removeprefix("id: ")) for line in text.splitlines() if line.startswith("id: ")]


def test_what_happens_is_sent_once_until_the_end() -> None:
    house = House(news(event(1, "queued")), news(), news(event(2), event(3, "completed"), finished=True))
    status, text = house.get()
    assert (status, numbers(text)) == (200, [1, 2, 3])
    assert [number for _, _, number in house.asked] == [0, 1, 1]
    first = next(line for line in text.splitlines() if line.startswith("data: "))
    assert json.loads(first.removeprefix("data: ")) == {
        "number": 1, "state": "queued", "attempt": 1, "failure": None, "at": "2026-12-31T12:00:00+00:00",
    }  # fmt: skip


def test_a_reader_comes_back_where_they_were() -> None:
    house = House(news(event(3, "completed"), finished=True))
    assert numbers(house.get("2")[1]) == [3]
    assert house.asked == [(LEO, JOB, 2)]


def test_a_reader_who_missed_nothing_waits_for_the_next_event() -> None:
    house = House(news(), news(), news(event(3, "completed"), finished=True))
    status, text = house.get("2")
    assert (status, numbers(text)) == (200, [3])
    assert [number for _, _, number in house.asked] == [2, 2, 2]


def test_the_database_is_not_asked_without_a_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jobs, "PAUSE_S", 0.1)
    monkeypatch.setattr(jobs, "LIFE_S", 0.25)
    house = House(news())
    house.get()
    assert 2 <= len(house.asked) <= 5


def test_a_browser_that_saw_the_end_is_told_to_stop() -> None:
    assert House(news(finished=True)).get("3") == (204, "")


def test_a_job_that_is_not_theirs_does_not_exist() -> None:
    status, text = House(None).get()
    assert (status, json.loads(text)["code"]) == (404, "no_such_job")


@pytest.mark.parametrize("seen", ["Leo", "-1", "1.5", "99999999999"])
def test_a_number_that_we_never_gave_is_refused_without_being_repeated(seen: str) -> None:
    house = House(news())
    status, text = house.get(seen)
    assert (status, json.loads(text)["code"], house.asked) == (422, "invalid_request", [])
    assert seen not in text.replace(json.loads(text)["trace_id"], "")


def test_after_a_sign_out_nothing_more_is_sent() -> None:
    house = House(news(event(1)), news(event(2), finished=True))

    def leave() -> None:
        house.person = None

    house.after_each = leave
    assert numbers(house.get()[1]) == [1]
    assert len(house.asked) == 1
    status, text = house.get()
    assert (status, json.loads(text)["code"]) == (401, "not_signed_in")


def test_the_person_is_recognised_again_at_each_question() -> None:
    house = House(news(event(1)), news(event(2), finished=True))
    mia = Actor(LEO.user_id, LEO.workspace_id, UUID(int=4))

    def change() -> None:
        house.person = mia

    house.after_each = change
    house.get()
    assert [actor for actor, _, _ in house.asked] == [LEO, mia]


def test_after_a_removal_nothing_more_is_sent() -> None:
    house = House(news(event(1)), None, news(event(2), finished=True))
    assert numbers(house.get()[1]) == [1]
    assert len(house.asked) == 2


def test_a_database_that_stops_for_a_moment_does_not_end_the_stream() -> None:
    down = Unavailable("database: a private name")
    house = House(news(event(1)), down, down, news(event(2, "completed"), finished=True))
    status, text = house.get()
    assert (status, numbers(text)) == (200, [1, 2])
    assert "private" not in text
    assert [number for _, _, number in house.asked] == [0, 1, 1, 1]
    assert House(down).get()[0] == 503


def test_a_stream_ends_and_the_browser_comes_back_soon(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(jobs, "LIFE_S", 0.05)
    house = House(news(event(1)), news())
    status, text = house.get()
    assert (status, numbers(text)) == (200, [1])
    assert "retry: 1000" in text
