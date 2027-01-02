"""A child says their answer, with the yes of an adult. What was understood goes back to their page."""

import logging
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text

from learniverse.modules.media.public import MOST_SOUND
from tests.fakes.listener import FakeListener
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect
from tests.integration.test_microphones import choose, mine
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

SPOKEN = "/api/v1/microphone/answer"
ASKED = {"language": "fr", "first": "3", "second": "6"}
SOUND = b"\x01\x02" * 800


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def leo(browser: TestClient, family: str) -> str:
    return add(browser, family, "Leo")


def say(
    browser: TestClient,
    sound: bytes = SOUND,
    asked: Mapping[str, str] = ASKED,
    headers: Mapping[str, str] = SAME_ORIGIN,
) -> Response:
    return browser.post(SPOKEN, params=asked, content=sound, headers=headers)


def told(answer: Response) -> tuple[int, object]:
    assert answer.headers["cache-control"] == "no-store"
    return answer.status_code, answer.json() if answer.is_success else answer.json()["code"]


@pytest.fixture
def allowed(browser: TestClient, family: str, leo: str) -> None:
    assert choose(browser, family, leo, "answering")[0] == 200
    enter(browser, family, leo)


@pytest.mark.usefixtures("allowed")
def test_a_child_says_their_answer(browser: TestClient, listener: FakeListener) -> None:
    assert mine(browser) == (200, {"allows": "answering"})
    for heard in ("first", "second", "unsure", "nothing"):
        listener.understands = heard
        assert told(say(browser)) == (200, {"heard": heard})
    assert listener.received == [(SOUND, "fr", 3, 6)] * 4


@pytest.mark.usefixtures("allowed")
def test_it_is_not_an_answer_to_the_lesson_and_nothing_is_kept(browser: TestClient, migrated: str) -> None:
    def rows() -> dict[str, int]:
        with connect("postgres", migrated).begin() as admin:
            names = admin.execute(
                text("""
                    SELECT format('%I.%I', schemaname, tablename) FROM pg_tables
                    WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
                """)
            ).scalars()
            return {name: admin.execute(text(f"SELECT count(*) FROM {name}")).scalar_one() for name in names}

    before = rows()
    assert len(before) > 20
    assert say(browser).status_code == 200
    assert rows() == before


@pytest.mark.parametrize("allows", [None, "trying", "nothing"])
def test_a_yes_to_something_else_is_not_a_yes_to_this(
    browser: TestClient, family: str, leo: str, listener: FakeListener, allows: str | None
) -> None:
    if allows:
        assert choose(browser, family, leo, allows)[0] == 200
    enter(browser, family, leo)
    assert told(say(browser)) == (403, "microphone_closed")
    assert listener.received == []


def test_the_yes_for_a_brother_is_not_a_yes_for_a_sister(
    browser: TestClient, family: str, leo: str, listener: FakeListener
) -> None:
    mia = add(browser, family, "Mia")
    choose(browser, family, leo, "answering")
    enter(browser, family, mia)
    assert told(say(browser)) == (403, "microphone_closed")
    assert listener.received == []


def test_an_adult_takes_it_back_while_the_sound_is_understood(
    browser: TestClient, leo: str, allowed: None, listener: FakeListener, migrated: str
) -> None:
    def take_back() -> None:
        with connect("postgres", migrated).begin() as admin:
            admin.execute(
                text("""
                    INSERT INTO learn.microphone_choices (workspace_id, profile_id, allows)
                    SELECT workspace_id, id, 'trying' FROM learn.profiles WHERE id = :leo
                """),
                {"leo": leo},
            )

    listener.meanwhile = take_back
    answer = say(browser)
    assert told(answer) == (403, "microphone_closed")
    assert len(listener.received) == 1
    assert "first" not in answer.text


def test_nobody_else_is_understood(
    browser: TestClient, provider: FakeProvider, family: str, leo: str, listener: FakeListener
) -> None:
    choose(browser, family, leo, "answering")
    # An adult says nothing in the place of a child.
    assert told(say(browser)) == (409, "no_active_profile")
    enter(browser, family, leo)
    for origin in ({}, {"Origin": "http://elsewhere.example"}):
        assert told(say(browser, headers=origin)) == (403, "foreign_origin")
    assert browser.get(SPOKEN, params=ASKED).status_code == 405
    browser.cookies.clear()
    assert told(say(browser)) == (401, "not_signed_in")
    assert listener.received == []


@pytest.mark.usefixtures("allowed")
@pytest.mark.parametrize(
    "wrong",
    [
        {"language": "es"},
        {"language": ""},
        {"first": "1"},
        {"second": "13"},
        {"first": "6"},
        {"first": "a third"},
        {"words": "a third"},
    ],
)
def test_what_is_badly_asked_is_refused(
    browser: TestClient, listener: FakeListener, wrong: dict[str, str]
) -> None:
    assert told(say(browser, asked={**ASKED, **wrong})) == (422, "invalid_request")
    assert listener.received == []


@pytest.mark.usefixtures("allowed")
def test_only_a_short_sound_goes_further(browser: TestClient, listener: FakeListener) -> None:
    for sound in (b"", b"abc"):
        assert told(say(browser, sound)) == (422, "invalid_request")
    assert told(say(browser, b"\0" * (MOST_SOUND + 2))) == (413, "too_large")
    assert listener.received == []
    assert told(say(browser, b"\0" * MOST_SOUND)) == (200, {"heard": "first"})


@pytest.mark.usefixtures("allowed")
def test_a_sound_that_does_not_say_its_size_is_counted(browser: TestClient, listener: FakeListener) -> None:
    def pieces(size: int) -> Callable[[], Response]:
        content = iter([b"\0" * 1_000] * (size // 1_000))
        return lambda: browser.post(SPOKEN, params=ASKED, content=content, headers=SAME_ORIGIN)

    assert told(pieces(4_000)()) == (200, {"heard": "first"})
    assert told(pieces(MOST_SOUND + 2_000)()) == (413, "too_large")
    assert len(listener.received) == 1


@pytest.mark.usefixtures("allowed")
def test_a_stopped_listener_is_told_and_nothing_is_written(
    browser: TestClient, listener: FakeListener, caplog: pytest.LogCaptureFixture
) -> None:
    listener.stopped = True
    with caplog.at_level(logging.DEBUG, logger="learniverse"):
        silent = say(browser)
    assert told(silent) == (503, "unavailable")
    assert silent.json()["retryable"] is True
    listener.stopped = False
    with caplog.at_level(logging.DEBUG, logger="learniverse"):
        assert say(browser).status_code == 200
    assert "first" not in caplog.text


@pytest.mark.usefixtures("allowed")
def test_a_child_has_one_answer_at_a_time(browser: TestClient, listener: FakeListener) -> None:
    listener.takes_s = 0.5
    with ThreadPoolExecutor(2) as both:
        answers = sorted(told(answer)[0] for answer in both.map(lambda _: say(browser), range(2)))
    assert answers == [200, 503]
    assert len(listener.received) == 1
    assert say(browser).status_code == 200
