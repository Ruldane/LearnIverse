"""Who receives the worksheet, and who receives its answer key."""

import json

import pytest
from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.fakes.renderer import FakeRenderer
from tests.fakes.visitor import sign_in
from tests.integration.test_profiles import add, enter, open_family
from tests.integration.test_worlds import back_to_the_adult, choose

SHEET = "/api/v1/worksheets/unit_fractions"
KEY = f"{SHEET}/answers"


def test_an_adult_reads_both_and_a_child_only_the_worksheet(
    browser: TestClient, provider: FakeProvider
) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    sheet, key = (browser.get(address, params={"locale": "en"}) for address in (SHEET, KEY))
    assert (sheet.status_code, key.status_code) == (200, 200)
    solutions = [one["because"] for one in key.json()["answers"]]
    assert len(solutions) == len(sheet.json()["exercises"]) == 6
    enter(browser, family, add(browser, family, "Leo"))
    assert browser.get(SHEET, params={"locale": "en"}).json() == sheet.json()
    refused = browser.get(KEY, params={"locale": "en"})
    assert (refused.status_code, refused.json()["code"]) == (403, "adult_only")
    assert not any(one in refused.text for one in solutions)


@pytest.mark.parametrize("address", [SHEET, KEY])
def test_nobody_and_nothing_else(browser: TestClient, provider: FakeProvider, address: str) -> None:
    assert browser.get(address, params={"locale": "en"}).status_code == 401
    sign_in(browser, provider)
    french = browser.get(address, params={"locale": "fr"}).json()
    assert french["title"] != browser.get(address, params={"locale": "en"}).json()["title"]
    assert browser.get(address, params={"locale": "xx"}).status_code == 422
    assert browser.get(address.replace("unit_fractions", "other"), params={"locale": "en"}).status_code == 422


def test_the_pdf_holds_the_document_that_this_person_may_read(
    browser: TestClient, provider: FakeProvider, renderer: FakeRenderer
) -> None:
    asked = {"locale": "en", "paper": "letter"}
    for address in (f"{SHEET}/pdf", f"{KEY}/pdf"):
        assert browser.get(address, params=asked).status_code == 401
    sign_in(browser, provider)
    family = open_family(browser)
    key = browser.get(f"{KEY}/pdf", params=asked)
    assert (key.status_code, key.content) == (200, b"%PDF-1.4 answers")
    enter(browser, family, add(browser, family, "Leo"))
    refused = browser.get(f"{KEY}/pdf", params=asked)
    assert (refused.status_code, refused.json()["code"]) == (403, "adult_only")
    sheet = browser.get(f"{SHEET}/pdf", params=asked)
    assert sheet.headers["content-type"] == "application/pdf"
    assert (
        sheet.headers["content-disposition"] == 'attachment; filename="learniverse-worksheet-1-en-letter.pdf"'
    )
    assert sheet.headers["cache-control"] == "no-store"
    written = browser.get(SHEET, params={"locale": "en"}).json()
    assert [(page, language, paper) for page, language, paper, _ in renderer.received] == [
        ("answers", "en", "letter"),
        ("worksheet", "en", "letter"),
    ]
    assert renderer.received[1][3] == written


def test_an_unknown_paper_and_a_stopped_renderer(
    browser: TestClient, provider: FakeProvider, renderer: FakeRenderer
) -> None:
    sign_in(browser, provider)
    assert browser.get(f"{SHEET}/pdf", params={"locale": "en", "paper": "poster"}).status_code == 422
    assert renderer.received == []
    renderer.stopped = True
    answer = browser.get(f"{SHEET}/pdf", params={"locale": "en", "paper": "a4"})
    assert (answer.status_code, answer.json()["code"]) == (503, "unavailable")
    assert browser.get(SHEET, params={"locale": "en"}).status_code == 200


def sheet_of(browser: TestClient, **asked: str) -> str:
    answer = browser.get(SHEET, params={"locale": "en", **asked})
    return str(answer.json()["world"]) if answer.is_success else str(answer.status_code)


def test_a_child_finds_the_sheet_of_their_place_and_can_take_another(
    browser: TestClient, provider: FakeProvider
) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    assert sheet_of(browser, world="chosen") == "mat"
    for world in ("workshop", "harbour"):
        assert choose(browser, world) == (200, world)
        assert sheet_of(browser, world="chosen") == world
    assert sheet_of(browser, world="workshop") == "workshop"
    # The page of the previous release does not say a place, and can draw one sheet only.
    assert sheet_of(browser) == "mat"
    assert sheet_of(browser, world="moon") == "422"
    back_to_the_adult(browser, provider)
    enter(browser, family, mia)
    assert sheet_of(browser, world="chosen") == "mat"


def test_an_adult_takes_any_sheet_and_learns_nothing_about_the_child(
    browser: TestClient, provider: FakeProvider
) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    enter(browser, family, add(browser, family, "Leo"))
    assert choose(browser, "harbour") == (200, "harbour")
    back_to_the_adult(browser, provider)
    assert sheet_of(browser, world="chosen") == "mat"
    assert [sheet_of(browser, world=world) for world in ("mat", "harbour", "workshop")] == [
        "mat",
        "harbour",
        "workshop",
    ]


def test_the_pdf_is_the_sheet_that_was_asked(
    browser: TestClient, provider: FakeProvider, renderer: FakeRenderer
) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    enter(browser, family, add(browser, family, "Leo"))
    assert choose(browser, "harbour") == (200, "harbour")
    asked = {"locale": "fr", "paper": "a4"}
    names = []
    for world in ("workshop", "chosen", "mat"):
        file = browser.get(f"{SHEET}/pdf", params={**asked, "world": world})
        assert file.status_code == 200
        names.append(file.headers["content-disposition"].split('"')[1])
    assert names == [
        "learniverse-worksheet-workshop-1-fr-a4.pdf",
        "learniverse-worksheet-harbour-1-fr-a4.pdf",
        "learniverse-worksheet-1-fr-a4.pdf",
    ]
    assert [document["world"] for *_, document in renderer.received] == ["workshop", "harbour", "mat"]
    # A page of the previous release gives no place, and shows the sheet of the mat.
    previous = browser.get(f"{SHEET}/pdf", params=asked)
    assert "worksheet-1-fr" in previous.headers["content-disposition"]
    assert len({json.dumps(document) for *_, document in renderer.received}) == 3
