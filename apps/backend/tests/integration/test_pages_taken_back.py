"""The yes ends while a lesson is being written: nothing more leaves, and that lesson is thrown away."""

import asyncio
from collections.abc import Callable
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.lessons.adapters.agreed_pages import PostgresAgreedPages
from learniverse.modules.lessons.public import NoRoom, PageSeen
from tests.integration.conftest import connect, url
from tests.integration.draft_house import NOW, Counting
from tests.integration.families import ACT_AS
from tests.integration.page_house import CAKE, SAID, PageHouse, admin
from tests.integration.test_profiles import add
from tests.integration.test_readings import profiles
from tests.integration.test_search import correct

__all__ = ["profiles"]
STATE = "SELECT state || ' ' || coalesce(failure, '') FROM ops.jobs WHERE kind = 'write_lesson' ORDER BY id"
WHO = "SELECT user_id || ' ' || workspace_id FROM iam.memberships"
LESSONS = "SELECT count(*) FROM content.lesson_drafts WHERE lesson IS NOT NULL"


@pytest.fixture
def house(browser: TestClient, migrated: str, profiles: str) -> PageHouse:
    return PageHouse(browser, migrated, f"{profiles}/{add(browser, profiles, 'Leo')}")


def who(house: PageHouse) -> tuple[UUID, UUID]:
    person, space = admin(house.database, WHO)[0].split()
    return UUID(person), UUID(space)


class BadFirst(Counting):
    """The first answer has to be repaired."""

    async def ask(self, order):  # type: ignore[no-untyped-def]
        answer = await super().ask(order)
        wrong = answer.outcome.model_copy(update={"text": "{}"})
        return answer.model_copy(update={"outcome": wrong}) if len(self.received) == 1 else answer


Ending = Callable[[PageHouse, str], object]


def _correct(house: PageHouse, _: str) -> object:
    document = house.pages()["pages"][0]["document_id"]
    return correct(house.browser, f"{house.child}/documents", document, "0/1", "On partage un gâteau.")


ENDINGS: dict[str, Ending] = {
    "taken back": lambda house, agreement: house.take_back(agreement),
    "corrected": _correct,
    "erased": lambda house, _: admin(house.database, "DELETE FROM content.documents"),
}


@pytest.mark.parametrize("ending", ENDINGS)
def test_before_the_first_order_nothing_leaves(house: PageHouse, ending: str) -> None:
    agreement = house.agreed()
    house.ask()
    ENDINGS[ending](house, agreement)
    house.work()
    assert house.gateway.received == []
    assert (house.draft()["state"], house.draft()["failure"]) == ("failed", "page_taken_back")
    assert house.ask()["pages"] == 0
    house.work()
    assert house.sent() == [[]], "the next lesson is written without it"


@pytest.mark.parametrize("ending", ENDINGS)
def test_between_two_orders_the_second_one_does_not_leave(house: PageHouse, ending: str) -> None:
    house.gateway = BadFirst()
    agreement = house.agreed()
    house.ask()
    house.gateway.during = lambda: ENDINGS[ending](house, agreement)
    house.work()
    assert house.sent() == [[SAID]]
    assert admin(house.database, STATE) == ["failed page_taken_back"]


def test_without_an_end_the_second_order_leaves(house: PageHouse) -> None:
    house.gateway = BadFirst()
    house.agreed()
    house.ask()
    house.work()
    assert house.sent() == [[SAID], [SAID]]
    assert house.draft()["state"] == "completed"


@pytest.mark.parametrize("ending", ENDINGS)
def test_while_the_model_answers_the_lesson_is_thrown_away(house: PageHouse, ending: str) -> None:
    agreement = house.agreed()
    house.ask()
    house.gateway.during = lambda: ENDINGS[ending](house, agreement)
    house.work()
    assert admin(house.database, STATE) == ["failed page_taken_back"]
    assert admin(house.database, LESSONS) == [0]


def test_one_of_two_pages_is_enough_to_stop(house: PageHouse) -> None:
    house.agreed()
    second = house.agreed("Un autre gâteau.")
    house.ask()
    house.take_back(second)
    house.work()
    assert house.gateway.received == []


def test_a_yes_said_after_the_request_is_for_the_next_lesson(house: PageHouse) -> None:
    house.ask()
    house.agreed()
    house.work()
    assert house.sent() == [[]]


def test_a_page_taken_back_then_agreed_again_does_not_wake_the_old_request(house: PageHouse) -> None:
    page = house.read(CAKE)
    [first] = house.agree(page)["pages"]
    house.ask()
    house.take_back(first["id"])
    house.agree(page)
    house.work()
    assert house.gateway.received == []


def test_a_lesson_that_is_written_stays_when_its_page_is_taken_back(house: PageHouse) -> None:
    agreement = house.agreed()
    house.ask()
    house.work()
    house.take_back(agreement)
    assert house.draft()["state"] == "completed"


def test_a_gateway_that_is_away_is_asked_later_with_the_same_pages(house: PageHouse) -> None:
    house.agreed()
    house.ask()
    house.gateway.away = True
    house.work()
    house.gateway.away = False
    house.agreed("Une page de plus.")
    admin(house.database, NOW)
    house.work()
    assert house.sent() == [[SAID]]


def test_two_adults_at_once_never_pass_the_four_pages(house: PageHouse) -> None:
    pages = [house.read([f"Page {number}."]) for number in range(6)]
    person, space = who(house)
    child = UUID(house.child.rpartition("/")[2])

    async def together() -> list[object]:
        engine = async_engine(url("learniverse_app", house.database))
        agreed = PostgresAgreedPages(Transactions(engine), "fixture")
        seen = [PageSeen(UUID(one["document_id"]), UUID(one["reading_id"]), 0, one["text"]) for one in pages]
        try:
            return await asyncio.gather(
                *(agreed.agree(Actor(person, space), child, one) for one in seen), return_exceptions=True
            )
        finally:
            await engine.dispose()

    said = asyncio.run(together())
    assert sum(isinstance(one, NoRoom) for one in said) == 2
    assert len(house.pages()["pages"]) == 4


def test_it_is_kept_who_said_yes_and_it_cannot_be_invented(house: PageHouse) -> None:
    house.agreed()
    person, space = who(house)
    assert admin(house.database, "SELECT agreed_by FROM content.page_agreements") == [person]
    lie = "INSERT INTO content.page_agreements"
    lie += " (workspace_id, profile_id, reading_id, page, text, recipient, {})"
    lie += " SELECT workspace_id, profile_id, reading_id, 1, text, recipient, {} FROM content.page_agreements"
    for field in ("agreed_by", "agreed_at", "id"):
        attack = lie.format(field, field)
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            connect("learniverse_app", house.database).begin() as api,
        ):
            api.execute(ACT_AS, {"who": str(person), "where": str(space), "child": ""})
            api.execute(text(attack))


@pytest.mark.parametrize(
    "attack",
    [
        "UPDATE content.page_agreements SET text = 'a'",
        "UPDATE content.page_agreements SET recipient = 'a'",
        "DELETE FROM content.page_agreements",
    ],
)
def test_the_words_of_a_yes_never_change(house: PageHouse, attack: str) -> None:
    house.agreed()
    person, space = who(house)
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        connect("learniverse_app", house.database).begin() as api,
    ):
        api.execute(ACT_AS, {"who": str(person), "where": str(space), "child": ""})
        api.execute(text(attack))


COPY = """
    INSERT INTO content.page_agreements (workspace_id, profile_id, reading_id, page, text, recipient)
    SELECT workspace_id, profile_id, reading_id, {page}, {words}, recipient FROM content.page_agreements
"""


@pytest.mark.parametrize(
    ("attack", "rule"),
    [
        (COPY.format(page="page", words="text"), "one_yes_for_a_page"),
        (COPY.format(page=1, words="repeat('a', 3001)"), "page_agreements_text_check"),
        (
            "UPDATE content.lesson_drafts SET agreements = array_fill(uuidv7(), ARRAY[5])",
            "lesson_drafts_agreements_check",
        ),
    ],
)
def test_the_database_holds_the_limits_alone(house: PageHouse, attack: str, rule: str) -> None:
    house.agreed()
    house.ask()
    with pytest.raises(DBAPIError, match=rule):
        admin(house.database, attack)


def test_taken_back_twice_it_keeps_its_first_moment(house: PageHouse) -> None:
    agreement = house.agreed()
    moment = "SELECT taken_back_at FROM content.page_agreements"
    house.take_back(agreement)
    first = admin(house.database, moment)
    house.take_back(agreement)
    assert admin(house.database, moment) == first


def test_the_worker_reads_no_agreement_and_receives_no_page_of_an_ended_one(house: PageHouse) -> None:
    agreement = house.agreed()
    house.ask()
    person, space = who(house)
    claim = text("SELECT id FROM ops.claim_job('{write_lesson}', 60)")
    opened = text("SELECT pages, recipient FROM content.open_draft(:job, 1)")
    with connect("learniverse_worker", house.database).begin() as worker:
        job = worker.execute(claim).scalar_one()
        worker.execute(ACT_AS, {"who": str(person), "where": str(space), "child": ""})
        row = worker.execute(opened, {"job": job}).one()
        assert (row.pages, row.recipient) == ([{"id": agreement, "text": SAID}], "fixture")
    house.take_back(agreement)
    with connect("learniverse_worker", house.database).begin() as worker:
        worker.execute(ACT_AS, {"who": str(person), "where": str(space), "child": ""})
        assert worker.execute(opened, {"job": job}).one().pages is None
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        connect("learniverse_worker", house.database).begin() as worker,
    ):
        worker.execute(text("SELECT * FROM content.page_agreements"))


@pytest.mark.parametrize("ended", [False, True])
def test_a_worker_of_the_previous_release_is_told_yes_or_no(house: PageHouse, ended: bool) -> None:
    agreement = house.agreed()
    house.ask()
    if ended:
        house.take_back(agreement)
    person, space = who(house)
    done = "UPDATE ops.jobs SET state = 'completed' WHERE kind = 'write_lesson' RETURNING id"
    [job] = admin(house.database, done)
    write = text("SELECT content.write_draft(:job, '{}', 'a', 'b')")
    with connect("learniverse_worker", house.database).begin() as worker:
        worker.execute(ACT_AS, {"who": str(person), "where": str(space), "child": ""})
        assert worker.execute(write, {"job": job}).scalar_one() is (not ended)
    assert admin(house.database, LESSONS) == [0 if ended else 1]


def test_a_child_and_another_family_find_no_row(house: PageHouse) -> None:
    house.agreed()
    person, space = who(house)
    child = house.child.rpartition("/")[2]
    for where, inside, seen in ((space, "", 1), (space, child, 0), (UUID(int=7), "", 0)):
        with connect("learniverse_app", house.database).begin() as api:
            api.execute(ACT_AS, {"who": str(person), "where": str(where), "child": inside})
            count = text("SELECT count(*) FROM content.page_agreements")
            assert api.execute(count).scalar_one() == seen
