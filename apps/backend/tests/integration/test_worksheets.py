"""Who receives the worksheet, and who receives its answer key."""

import pytest
from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.test_profiles import add, enter, open_family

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
