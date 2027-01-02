"""The conversations of the studio, and the line that a child says there. Nothing of a rehearsal is kept."""

from collections.abc import Mapping

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text

from learniverse.modules.media.public import MOST_LINE_SOUND, MOST_SOUND
from tests.fakes.listener import FakeListener
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect
from tests.integration.test_microphones import choose
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family
from tests.integration.test_spoken_answers import say as say_answer

SCENES = "/api/v1/studio/scenes"
SPOKEN = "/api/v1/microphone/line"
ASKED = {"language": "en", "scene": "library", "turn": "1"}
SOUND = b"\x01\x02" * 800
LINES = (
    "Hello, I am looking for a book about volcanoes.",
    "Where is the volcano shelf?",
    "I need some help, please.",
)


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def leo(browser: TestClient, family: str) -> str:
    return add(browser, family, "Leo")


@pytest.fixture
def allowed(browser: TestClient, family: str, leo: str) -> None:
    assert choose(browser, family, leo, "answering")[0] == 200
    enter(browser, family, leo)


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


def test_a_child_and_an_adult_read_the_conversations(browser: TestClient, family: str, leo: str) -> None:
    for reader in ("adult", "child"):
        if reader == "child":
            enter(browser, family, leo)
        for language, title in (("en", "Ask for a book"), ("fr", "Demander un livre")):
            answer = browser.get(SCENES, params={"language": language})
            assert answer.status_code == 200
            [first, *others] = answer.json()
            assert len(others) == 2
            assert (first["id"], first["title"]) == ("library", title)
            assert set(first) == {"id", "title", "plays", "goal", "turns"}
            assert set(first["turns"][0]) == {"says", "lines"}
            assert set(first["turns"][0]["lines"][0]) == {"text", "note", "reply"}


def test_nobody_else_reads_them(browser: TestClient, provider: FakeProvider) -> None:
    assert told(browser.get(SCENES, params={"language": "en"})) == (401, "not_signed_in")
    sign_in(browser, provider)
    for wrong in ({}, {"language": "es"}):
        assert told(browser.get(SCENES, params=wrong)) == (422, "invalid_request")


@pytest.mark.usefixtures("allowed")
def test_a_child_says_a_line(browser: TestClient, listener: FakeListener) -> None:
    for heard in ("first", "second", "third", "nothing"):
        listener.understands_line = heard
        assert told(say(browser)) == (200, {"heard": heard})
    # The server knows the lines: the page cannot have something else listened for.
    assert listener.lines == [(SOUND, "en", LINES)] * 4
    assert listener.received == []
    say(browser, asked={"language": "fr", "scene": "game", "turn": "3"})
    assert listener.lines[-1][2][0] == "Non. Tu peux me les expliquer\xa0?"


@pytest.mark.usefixtures("allowed")
def test_nothing_of_a_rehearsal_is_kept(browser: TestClient, migrated: str) -> None:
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
    assert browser.get(SCENES, params={"language": "en"}).status_code == 200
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
    assert listener.lines == []


def test_an_adult_takes_it_back_while_the_line_is_understood(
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
    assert len(listener.lines) == 1
    assert "first" not in answer.text


def test_nobody_else_is_understood(
    browser: TestClient, family: str, leo: str, listener: FakeListener
) -> None:
    choose(browser, family, leo, "answering")
    assert told(say(browser)) == (409, "no_active_profile")
    enter(browser, family, leo)
    for origin in ({}, {"Origin": "http://elsewhere.example"}):
        assert told(say(browser, headers=origin)) == (403, "foreign_origin")
    browser.cookies.clear()
    assert told(say(browser)) == (401, "not_signed_in")
    assert listener.lines == []


@pytest.mark.usefixtures("allowed")
@pytest.mark.parametrize(
    "wrong",
    [
        {"language": "es"},
        {"scene": "bank"},
        {"scene": ""},
        {"turn": "0"},
        {"turn": "4"},
        {"turn": "one"},
        {"line": "I am a cat."},
    ],
)
def test_what_is_badly_asked_is_refused(
    browser: TestClient, listener: FakeListener, wrong: dict[str, str]
) -> None:
    assert told(say(browser, asked={**ASKED, **wrong})) == (422, "invalid_request")
    assert listener.lines == []


@pytest.mark.usefixtures("allowed")
def test_a_line_can_be_longer_than_an_answer(browser: TestClient, listener: FakeListener) -> None:
    for sound in (b"", b"abc"):
        assert told(say(browser, sound)) == (422, "invalid_request")
    assert told(say(browser, b"\0" * (MOST_LINE_SOUND + 2))) == (413, "too_large")
    assert listener.lines == []
    assert told(say(browser, b"\0" * MOST_LINE_SOUND)) == (200, {"heard": "first"})
    assert MOST_SOUND < MOST_LINE_SOUND == 12 * 32_000


@pytest.mark.usefixtures("allowed")
def test_a_stopped_listener_is_told(browser: TestClient, listener: FakeListener) -> None:
    listener.stopped = True
    silent = say(browser)
    assert told(silent) == (503, "unavailable")
    assert silent.json()["retryable"] is True


@pytest.mark.usefixtures("allowed")
def test_an_answer_of_the_lesson_is_as_before(browser: TestClient, listener: FakeListener) -> None:
    assert told(say_answer(browser)) == (200, {"heard": "first"})
    assert listener.lines == []
