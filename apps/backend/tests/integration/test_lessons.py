"""A lesson that stays where the child left it, and that nobody else reaches."""

import asyncio
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.bootstrap.catalog import postgres_catalog
from learniverse.kernel.access import Actor
from learniverse.modules.operations.adapters.refusals import PostgresRefusals
from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.conftest import connect
from tests.integration.test_changes import Home
from tests.integration.test_parity import assistant, by_page
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

KEPT = "SELECT observation FROM assessment.attempts ORDER BY profile_id, session_id, turn"


def start(browser: TestClient) -> dict[str, Any]:
    asked = {"lesson": "unit_fractions", "locale": "en", "request_id": str(uuid4())}
    return by_page(browser, "lesson_start", asked)


def now(browser: TestClient) -> Any:
    said = by_page(browser, "lesson_get", {"locale": "en"})
    return said["session"] if "session" in said else said["code"]


def reply(at: dict[str, Any], answer: str) -> dict[str, Any]:
    said = {"session_id": at["session_id"], "turn": at["turn"], "answer": answer, "locale": "en"}
    return said | {"request_id": str(uuid4())}


def answer(browser: TestClient, at: dict[str, Any], side: str) -> dict[str, Any]:
    return by_page(browser, "attempt_submit", reply(at, side))


def ask_help(at: dict[str, Any]) -> dict[str, Any]:
    asked = {"session_id": at["session_id"], "turn": at["turn"], "locale": "en"}
    return asked | {"request_id": str(uuid4())}


def another_visit(browser: TestClient, provider: FakeProvider, family: str, child: str) -> None:
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    browser.cookies.clear()
    sign_in(browser, provider)
    enter(browser, family, child)


def rows(database: str, query: str = KEPT) -> list[Any]:
    with connect("postgres", database).begin() as admin:
        return list(admin.execute(text(query)).scalars())


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def test_a_child_finds_the_same_question_after_a_new_sign_in(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    assert now(browser) is None
    at = answer(browser, start(browser), "second")
    assert (at["turn"], at["last"], at["question"]["help"]) == (2, "incorrect", "strips")
    another_visit(browser, provider, family, leo)
    assert now(browser) == start(browser) == at
    for side in ("first", "second", "second", "first", "second", "first"):
        at = answer(browser, at, side)
    assert (at["state"], now(browser)) == ("done", at)
    assert rows(migrated) == ["incorrect", "assisted_correct", *["independent_correct"] * 5]
    again = start(browser)
    assert (again["turn"], now(browser)) == (1, again)
    assert len(rows(migrated, "SELECT id FROM tutor.sessions")) == 2


def test_help_that_was_asked_is_found_again(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    at = start(browser)
    helped = by_page(browser, "hint_request", ask_help(at))
    assert (helped["turn"], helped["last"], helped["question"]["help"]) == (1, None, "strips")
    another_visit(browser, provider, family, mia)
    start(browser)
    assert by_page(browser, "hint_request", ask_help(at))["code"] == "question_changed"
    assert now(browser)["question"]["help"] == "none"
    another_visit(browser, provider, family, leo)
    assert now(browser) == start(browser) == helped
    assert answer(browser, helped, "first")["last"] == "assisted_correct"
    assert rows(migrated, "SELECT helped FROM assessment.attempts") == [True]
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    browser.cookies.clear()
    sign_in(browser, provider)
    assert by_page(browser, "hint_request", ask_help(at))["code"] == "no_active_profile"


def test_two_children_each_have_their_own_lesson(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    at = start(browser)
    another_visit(browser, provider, family, mia)
    assert now(browser) is None
    assert answer(browser, at, "first")["code"] == "question_changed"
    start(browser)
    assert answer(browser, at, "first")["code"] == "question_changed"
    another_visit(browser, provider, family, leo)
    assert now(browser) == at
    assert rows(migrated) == []


def test_an_adult_has_no_lesson(browser: TestClient, family: str) -> None:
    add(browser, family, "Leo")
    assert (now(browser), start(browser)["code"]) == ("no_active_profile", "no_active_profile")


def test_a_removed_adult_ends_the_lesson(browser: TestClient, family: str, migrated: str) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    at = start(browser)
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert answer(browser, at, "first")["code"] == now(browser) == "no_active_profile"
    assert rows(migrated) == []


def test_both_channels_follow_the_same_lesson(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    assert browser.put(f"{family}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    enter(browser, family, leo)
    token, old = provider.assistant_token(), provider.assistant_token(scope="lesson:read teacher:write")

    def ask(name: str, asked: dict[str, Any], token: str = token) -> dict[str, Any]:
        return call(assistant(migrated, provider), token, name, asked)

    assert ask("lesson_get", {"locale": "fr"}) == {"session": None}
    begin = {"lesson": "unit_fractions", "locale": "en", "request_id": str(uuid4())}
    at = ask("lesson_start", begin)
    assert by_page(browser, "lesson_start", begin) == at == now(browser)
    first = reply(at, "first")
    after = by_page(browser, "attempt_submit", first)
    assert ask("attempt_submit", first) == after
    for wrong, code in (
        (reply(at, "second"), "question_changed"),
        (first | {"answer": "second"}, "request_reused"),
        (first | {"answer": "both"}, "invalid_input"),
    ):
        refused = ask("attempt_submit", wrong)
        assert by_page(browser, "attempt_submit", wrong) == refused
        assert refused["code"] == code
    wish = ask_help(after)
    helped = ask("hint_request", wish)
    assert by_page(browser, "hint_request", wish) == helped == now(browser)
    assert helped["question"]["help_asked"]
    assert by_page(browser, "hint_request", ask_help(at)) == ask("hint_request", ask_help(at))
    assert ask("hint_request", ask_help(at))["code"] == "question_changed"
    assert ask("attempt_submit", reply(after, "second"))["last"] == "assisted_correct"
    for name in ("lesson_get", "lesson_start", "attempt_submit", "hint_request"):
        assert ask(name, {}, old)["code"] == "missing_scope"
    assert rows(migrated, "SELECT by_assistant FROM assessment.attempts ORDER BY turn") == [False, True]


class TestTheDatabaseAlone:
    @pytest.fixture
    def home(self, migrated: str) -> Home:
        return Home(migrated)

    def ask(self, home: Home, *calls: tuple[Actor, str, dict[str, Any]]) -> list[Any]:
        """All at the same moment, on several connections."""

        async def story(begin: Any, receipts: Any) -> list[Any]:
            dispatcher = Dispatcher(postgres_catalog(begin), PostgresRefusals(begin), receipts)

            async def one(actor: Actor, name: str, asked: dict[str, Any]) -> Any:
                try:
                    caller = Caller(actor, frozenset({"practice:use"}), "http")
                    return (await dispatcher.invoke(caller, name, asked)).model_dump(mode="json")
                except ActionRefused as refused:
                    return refused.code

            return list(await asyncio.gather(*(one(*each) for each in calls)))

        return home.use(story)

    def begin(self, home: Home, actor: Actor) -> dict[str, Any]:
        asked = {"lesson": "unit_fractions", "locale": "en", "request_id": str(uuid4())}
        [at] = self.ask(home, (actor, "lesson_start", asked))
        started: dict[str, Any] = at
        return started

    def test_two_starts_at_the_same_moment_open_one_session(self, home: Home) -> None:
        def begin() -> tuple[Actor, str, dict[str, Any]]:
            asked = {"lesson": "unit_fractions", "locale": "en", "request_id": str(uuid4())}
            return home.leo, "lesson_start", asked

        at, *others = self.ask(home, *(begin() for _ in range(5)))
        assert others == [at] * 4
        assert len(home.families.admin("SELECT id FROM tutor.sessions")) == 1

    def test_one_question_receives_one_answer(self, home: Home) -> None:
        at = self.begin(home, home.leo)
        said = self.ask(home, *((home.leo, "attempt_submit", reply(at, "first")) for _ in range(5)))
        assert said.count("question_changed") == 4
        assert home.families.admin(KEPT) == ["independent_correct"]

    def test_help_and_an_answer_at_the_same_moment(self, home: Home) -> None:
        """Whoever is first: the answer says whether the strips were there before it."""
        at = self.begin(home, home.leo)
        helped, answered = self.ask(
            home, (home.leo, "hint_request", ask_help(at)), (home.leo, "attempt_submit", reply(at, "first"))
        )
        expected = "independent_correct" if helped == "question_changed" else "assisted_correct"
        assert answered["last"] == expected
        assert home.families.admin(KEPT) == [expected]

    def test_help_is_kept_for_one_lesson(self, home: Home) -> None:
        self.begin(home, home.leo)
        home.families.admin("UPDATE tutor.sessions SET ended_at = now()")
        self.ask(home, (home.leo, "hint_request", ask_help(self.begin(home, home.leo))))
        assert home.families.admin("SELECT help_turn FROM tutor.sessions ORDER BY id") == [None, 1]

    def test_the_rows_of_others_do_not_exist(self, home: Home) -> None:
        at = self.begin(home, home.leo)
        self.ask(home, (home.leo, "attempt_submit", reply(at, "first")))
        found = home.families
        nobody = [(), (found.ana, found.anas), (found.ben, found.bens, home.zoe.profile_id)]
        siblings = [
            (found.ana, found.anas, home.mia.profile_id),
            (found.ben, found.anas, home.leo.profile_id),
        ]
        for who in [*nobody, *siblings]:
            with found.api(*who) as api:
                for table in ("tutor.sessions", "assessment.attempts"):
                    assert api.execute(text(f"SELECT 1 FROM {table}")).all() == []
                assert api.execute(text("UPDATE tutor.sessions SET ended_at = now()")).rowcount == 0

    def test_an_answer_cannot_join_the_lesson_of_somebody_else(self, home: Home) -> None:
        session, found = self.begin(home, home.leo)["session_id"], home.families
        add_one = """
            INSERT INTO assessment.attempts (workspace_id, profile_id, session_id, turn, scene, first_parts,
                second_parts, helped, answer, observation, by_assistant)
            VALUES (:space, :child, :session, 1, 'strips', 3, 6, false, 'first', 'independent_correct', false)
        """
        mine = {"space": found.anas, "session": UUID(session)}
        for child, reason in (
            (home.mia.profile_id, "foreign key"),
            (home.leo.profile_id, "row-level security"),
        ):
            with (
                pytest.raises(DBAPIError, match=reason),
                found.api(found.ana, found.anas, home.mia.profile_id) as mia,
            ):
                mia.execute(text(add_one), mine | {"child": child})

    def test_an_ended_lesson_takes_no_answer(self, home: Home) -> None:
        """Even when its answers do not lead to an end, as after a change of the questions."""
        at = self.begin(home, home.leo)
        home.families.admin("UPDATE tutor.sessions SET ended_at = now()")
        assert self.ask(home, (home.leo, "attempt_submit", reply(at, "first"))) == ["question_changed"]
        assert home.families.admin(KEPT) == []

    def test_an_ended_lesson_never_keeps_the_child(self, home: Home) -> None:
        """Another release may read its answers in another way. The child can always start again."""
        at = self.begin(home, home.leo)
        home.families.admin("UPDATE tutor.sessions SET ended_at = now()")
        assert self.ask(home, (home.leo, "lesson_get", {"locale": "en"})) == [{"session": None}]
        assert self.begin(home, home.leo)["session_id"] != at["session_id"]

    def test_an_answer_that_was_given_does_not_change(self, home: Home) -> None:
        self.ask(home, (home.leo, "attempt_submit", reply(self.begin(home, home.leo), "second")))
        found = home.families
        for change in ("UPDATE assessment.attempts SET answer = 'first'", "DELETE FROM assessment.attempts"):
            with (
                pytest.raises(DBAPIError, match="permission denied"),
                found.api(found.ana, found.anas, home.leo.profile_id) as leo,
            ):
                leo.execute(text(change))

    def test_everything_goes_with_the_child(self, home: Home) -> None:
        self.ask(home, (home.leo, "attempt_submit", reply(self.begin(home, home.leo), "second")))
        home.families.admin("DELETE FROM learn.profiles WHERE alias = 'Leo'")
        assert home.families.admin(KEPT) == home.families.admin("SELECT id FROM tutor.sessions") == []
