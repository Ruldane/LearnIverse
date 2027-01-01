"""An adult says yes to one page, its words and who receives them. Nothing of it leaves before, nor after."""

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in, visit
from tests.integration.conftest import url
from tests.integration.page_house import CAKE, SAID, PageHouse, admin
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family
from tests.integration.test_readings import profiles
from tests.integration.test_search import correct

__all__ = ["profiles"]
NOBODY_AGREED = {"recipient": "fixture", "pages": []}


@pytest.fixture
def house(browser: TestClient, migrated: str, profiles: str) -> PageHouse:
    return PageHouse(browser, migrated, f"{profiles}/{add(browser, profiles, 'Leo')}")


def test_without_a_yes_no_page_leaves(house: PageHouse) -> None:
    house.read(CAKE)
    assert house.pages() == NOBODY_AGREED
    assert house.ask()["pages"] == 0
    house.work()
    assert house.draft()["state"] == "completed"
    assert house.sent() == [[]]
    assert "gâteau" not in house.gateway.received[0].model_dump_json()
    assert house.gateway.received[0].only_for is None


def test_a_page_that_an_adult_agreed_to_is_in_the_order_word_for_word(house: PageHouse) -> None:
    page = house.read(CAKE)
    [kept] = house.agree(page)["pages"]
    assert (kept["text"], kept["document_id"], kept["page"]) == (SAID, page["document_id"], 0)
    assert kept["ended"] is None
    assert house.pages()["pages"] == [kept]
    assert house.ask()["pages"] == 1
    house.work()
    assert house.sent() == [[SAID]]
    [order] = house.gateway.received
    assert order.only_for == "fixture"
    assert house.draft()["pages"] == 1
    for ours in (kept["id"], page["document_id"], page["reading_id"]):
        assert ours not in order.model_dump_json(), "where it comes from stays here"


def test_what_was_corrected_is_what_an_adult_agrees_to(house: PageHouse) -> None:
    page = house.read(CAKE)
    documents = f"{house.child}/documents"
    correct(house.browser, documents, page["document_id"], "0/1", "On partage un gâteau.")
    correct(house.browser, documents, page["document_id"], "0/0", None)
    assert house.agree(page) == (409, "page_changed"), "the words of before"
    now = "On partage un gâteau.\nCombien font 1/6 et 1/8 ?"
    assert house.agree(page, text=now)["pages"][0]["text"] == now
    house.ask()
    house.work()
    assert house.sent() == [[now]]


def test_a_correction_ends_the_yes_until_an_adult_says_it_again(house: PageHouse) -> None:
    page = house.read(CAKE)
    [before] = house.agree(page)["pages"]
    documents = f"{house.child}/documents"
    correct(house.browser, documents, page["document_id"], "0/1", "On partage un gâteau.")
    [ended] = house.pages()["pages"]
    assert (ended["id"], ended["ended"]) == (before["id"], "changed")
    assert house.ask()["pages"] == 0
    house.work()
    assert house.sent() == [[]]
    [again] = house.agree(page, text=SAID.replace("Léa", "On"))["pages"]
    assert again["ended"] is None
    assert again["id"] != before["id"]


def test_a_page_taken_back_is_in_no_later_order(house: PageHouse) -> None:
    first, second = house.agreed(), house.agreed("Un autre gâteau.")
    assert [one["id"] for one in house.take_back(first)["pages"]] == [second]
    assert house.take_back(first)["pages"] == house.pages()["pages"], "said twice"
    house.ask()
    house.work()
    assert house.sent() == [["Un autre gâteau."]]


def test_a_yes_that_was_taken_back_can_be_said_again(house: PageHouse) -> None:
    page = house.read(CAKE)
    [first] = house.agree(page)["pages"]
    assert house.agree(page)["pages"] == [first], "said twice, it is the same yes"
    house.take_back(first["id"])
    [second] = house.agree(page)["pages"]
    assert second["id"] != first["id"]


@pytest.mark.parametrize(
    "wrong", [{"reading_id": str(uuid4())}, {"document_id": str(uuid4())}, {"page": 1}, {"page": 149}]
)
def test_a_page_that_is_not_there_is_not_agreed(house: PageHouse, wrong: dict[str, Any]) -> None:
    assert house.agree(house.read(CAKE), **wrong) == (404, "no_such_page")
    assert house.pages() == NOBODY_AGREED


@pytest.mark.parametrize(
    "wrong", [{"page": -1}, {"page": 150}, {"text": ""}, {"text": None}, {"recipient": ""}, {"more": 1}]
)
def test_a_yes_that_makes_no_sense_is_refused(house: PageHouse, wrong: dict[str, Any]) -> None:
    assert house.agree(house.read(CAKE), **wrong) == (422, "invalid_request")


def test_a_page_without_a_word_has_nothing_to_agree_to(house: PageHouse) -> None:
    page = house.read([], ["Une part."])
    assert house.agree(page, text="Une part.") == (404, "no_such_page")


def test_four_pages_at_most_and_a_page_that_is_taken_back_leaves_its_place(house: PageHouse) -> None:
    kept = [house.agreed(f"Page {number}.") for number in range(4)]
    fifth = house.read(["Page 5."])
    assert house.agree(fifth) == (409, "no_room")
    house.take_back(kept[0])
    assert len(house.agree(fifth)["pages"]) == 4


def test_all_that_is_agreed_to_fits_in_one_order(house: PageHouse) -> None:
    """Counted in bytes. Otherwise a page would be left out and nobody would know."""
    house.agreed("é" * 1_000)
    other = house.read(["a" * 1_001])
    assert house.agree(other) == (409, "no_room")
    house.agreed("a" * 1_000)
    house.ask()
    house.work()
    assert [len(pages) for pages in house.sent()] == [2]


def test_a_page_that_is_too_long_alone_says_why(house: PageHouse) -> None:
    """An adult can then leave lines out. A bad request would only say to try again."""
    assert house.agree(house.read(["a" * 4_000, "b" * 4_000])) == (409, "no_room")


def test_a_new_page_is_counted_in_bytes_too(house: PageHouse) -> None:
    house.agreed("a" * 1_001)
    assert house.agree(house.read(["é" * 1_000])) == (409, "no_room")


def test_the_yes_names_who_receives(house: PageHouse, migrated: str, provider: FakeProvider) -> None:
    page = house.read(CAKE)
    assert house.agree(page, recipient="anthropic") == (409, "page_changed"), "another screen"
    house.agree(page)
    with visit(url("learniverse_app", migrated), provider, recipient="anthropic") as other:
        sign_in(other, provider)
        elsewhere = PageHouse(other, migrated, house.child)
        told = elsewhere.pages()
        assert (told["recipient"], told["pages"][0]["ended"]) == ("anthropic", "recipient")
        assert elsewhere.ask()["pages"] == 0
        [again] = elsewhere.agree(page, recipient="anthropic")["pages"]
        assert again["ended"] is None


def test_the_gateway_checks_by_itself_who_receives(house: PageHouse) -> None:
    """The settings of the two processes differ: nothing leaves, and the adult can ask again."""
    house.agreed()
    house.ask()
    house.gateway.inside._provider.name = "other"  # type: ignore[misc]
    house.work()
    assert (house.draft()["state"], house.draft()["failure"]) == ("failed", "another_recipient")


def test_under_an_explanation_an_adult_reads_the_page_on_which_it_rests(house: PageHouse) -> None:
    agreement = house.agreed()
    house.ask()
    house.work()
    evidence = "jsonb_set(lesson, '{explanations,0,evidence,1}', to_jsonb('page:' || cast(:page AS text)))"
    admin(house.database, f"UPDATE content.lesson_drafts SET lesson = {evidence}", page=agreement)
    [explanation] = house.draft()["lesson"]["explanations"]
    assert (len(explanation["rests_on"]), explanation["pages"]) == (1, [SAID])
    house.take_back(agreement)
    assert house.draft()["lesson"]["explanations"][0]["pages"] == [SAID], "they still judge the lesson"
    admin(house.database, "DELETE FROM content.documents")
    told = house.draft()
    assert (told["state"], told["pages"]) == ("completed", 1)
    assert told["lesson"]["explanations"][0]["pages"] == []


def test_a_brother_or_a_sister_is_another_yes(house: PageHouse, profiles: str) -> None:
    page = house.read(CAKE)
    house.agree(page)
    mia = PageHouse(house.browser, house.database, f"{profiles}/{add(house.browser, profiles, 'Mia')}")
    assert mia.pages() == NOBODY_AGREED
    assert mia.agree(page) == (404, "no_such_page")
    mia.take_back(house.pages()["pages"][0]["id"])
    assert len(house.pages()["pages"]) == 1
    assert mia.ask()["pages"] == 0


def test_an_erased_document_takes_its_yes_with_it(house: PageHouse) -> None:
    page = house.read(CAKE)
    house.agree(page)
    erased = house.browser.delete(f"{house.child}/documents/{page['document_id']}", headers=SAME_ORIGIN)
    assert erased.status_code == 204
    assert house.pages() == NOBODY_AGREED
    assert admin(house.database, "SELECT count(*) FROM content.page_agreements") == [0]


def test_only_the_adults_of_the_family(house: PageHouse, provider: FakeProvider, profiles: str) -> None:
    page = house.read(CAKE)
    house.agree(page)
    agreement = house.pages()["pages"][0]["id"]

    def everything() -> list[Any]:
        return [house.pages(), house.agree(page), house.take_back(agreement)]

    foreign = house.browser.post(
        f"{house.child}/lesson-pages", json=page, headers={"Origin": "https://evil.test"}
    )
    assert foreign.status_code == 403
    enter(house.browser, profiles, house.child.rpartition("/")[2])
    assert everything() == [(403, "adult_only")] * 3
    sign_in(house.browser, provider, "somebody-else")
    open_family(house.browser)
    assert everything() == [(404, "no_such_profile")] * 3
    house.browser.cookies.clear()
    assert everything() == [(401, "not_signed_in")] * 3
    assert admin(
        house.database, "SELECT count(*) FROM content.page_agreements WHERE taken_back_at IS NULL"
    ) == [1]


def test_no_word_of_the_page_is_in_the_log(house: PageHouse, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("DEBUG", logger="learniverse")
    house.agreed()
    house.ask()
    house.work()
    assert "gâteau" not in caplog.text
    assert "Léa" not in caplog.text
