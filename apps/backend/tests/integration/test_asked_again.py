"""An address is asked again: what is kept stays as it is, and what changed comes beside it."""

import pytest
from fastapi.testclient import TestClient

from learniverse.modules.ingest.public import Fetched
from tests.fakes.fetcher import FakeFetcher
from tests.integration.test_imports import fetcher, give, leo, profiles, turn, web, work
from tests.integration.test_profiles import SAME_ORIGIN

__all__ = ["fetcher", "leo", "profiles", "web"]
PAGE = "https://school.example/cake"


def brings(fetcher: FakeFetcher, words: str) -> None:
    fetcher.brings = Fetched(PAGE, "text/plain", words.encode())


@pytest.fixture
def kept(browser: TestClient, migrated: str, web: str, leo: str, fetcher: FakeFetcher) -> str:
    """The document that the first question gave."""
    turn(browser, web, "given")
    brings(fetcher, "The cake\n3/4 is left.")
    give(browser, leo, PAGE)
    assert work(migrated, fetcher)
    [document] = browser.get(leo).json()
    identifier: str = document["id"]
    return identifier


def test_a_page_that_did_not_change_is_one_document_with_two_days(
    browser: TestClient, migrated: str, leo: str, fetcher: FakeFetcher, kept: str
) -> None:
    before = browser.get(leo).json()
    give(browser, leo, PAGE)
    assert work(migrated, fetcher)
    assert browser.get(leo).json() == before
    again, first = browser.get(f"{leo}/imports").json()
    assert (again["document_id"], first["document_id"]) == (kept, kept)
    assert first["opened_at"] < again["opened_at"]


def test_a_page_that_changed_is_another_document_and_the_first_stays(
    browser: TestClient, migrated: str, leo: str, fetcher: FakeFetcher, kept: str
) -> None:
    brings(fetcher, "The cake\n3/5 is left.")
    give(browser, leo, PAGE)
    assert work(migrated, fetcher)
    again, first = browser.get(f"{leo}/imports").json()
    assert first["document_id"] == kept != again["document_id"]
    assert browser.get(f"{leo}/{kept}/content").text == "The cake\n3/4 is left."
    assert browser.get(f"{leo}/{again['document_id']}/content").text == "The cake\n3/5 is left."
    # The adult chooses. Erasing one leaves the other, with its own address and its own day.
    assert browser.delete(f"{leo}/{kept}", headers=SAME_ORIGIN).status_code == 204
    assert [one["id"] for one in browser.get(leo).json()] == [again["document_id"]]
    assert browser.get(f"{leo}/imports").json() == [again]


def test_a_page_that_went_away_takes_nothing_with_it(
    browser: TestClient, migrated: str, leo: str, fetcher: FakeFetcher, kept: str
) -> None:
    fetcher.refuses = "not_found"
    give(browser, leo, PAGE)
    assert work(migrated, fetcher)
    again, first = browser.get(f"{leo}/imports").json()
    assert (again["failure"], first["document_id"]) == ("not_found", kept)
    assert browser.get(f"{leo}/{kept}/content").text == "The cake\n3/4 is left."
