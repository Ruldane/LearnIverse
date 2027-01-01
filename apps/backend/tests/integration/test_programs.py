"""Who reads what official texts ask for."""

from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.test_profiles import add, enter, open_family

ASKED = "/api/v1/programs/compare_unit_fractions"


def test_an_adult_reads_each_territory_in_their_language(browser: TestClient, provider: FakeProvider) -> None:
    assert browser.get(ASKED, params={"locale": "fr"}).status_code == 401
    sign_in(browser, provider)
    france, *others = browser.get(ASKED, params={"locale": "fr"}).json()
    assert [france["jurisdiction"], *(one["jurisdiction"] for one in others)] == [
        "FR",
        "GB-ENG",
        "CA-BC",
        "US-CA",
    ]
    [passage] = france["passages"]
    assert (passage["grade"], passage["language"], passage["label"]) == ("CE1", "fr", "found")
    assert passage["says"].startswith("À partir de")
    assert (passage["source"]["kind"], passage["source"]["read_on"]) == ("guidance", "2027-01-01")
    english = browser.get(ASKED, params={"locale": "en"}).json()[0]["passages"][0]
    assert english["says"].startswith("From the fourth")


def test_nothing_else_and_nobody_else(browser: TestClient, provider: FakeProvider) -> None:
    sign_in(browser, provider)
    assert browser.get(ASKED, params={"locale": "xx"}).status_code == 422
    assert browser.get(ASKED.replace("compare", "eat"), params={"locale": "en"}).status_code == 422
    family = open_family(browser)
    enter(browser, family, add(browser, family, "Leo"))
    refused = browser.get(ASKED, params={"locale": "en"})
    assert (refused.status_code, refused.json()["code"]) == (403, "adult_only")
