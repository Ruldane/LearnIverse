"""Who reads the list of official sources, and what it says of each one."""

from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.test_profiles import add, enter, open_family

SOURCES = "/api/v1/sources"


def test_an_adult_reads_what_was_read_and_what_was_not(browser: TestClient, provider: FakeProvider) -> None:
    assert browser.get(SOURCES).status_code == 401
    sign_in(browser, provider)
    sources = {one["id"]: one for one in browser.get(SOURCES).json()}
    guide, program = sources["fr-fractions-guide-2025"], sources["fr-maths-cycle-2-2024"]
    assert (guide["state"], guide["kind"], guide["depends_on"]) == ("unreviewed", "guidance", [program["id"]])
    assert (program["state"], program["read_on"]) == ("not_read", None)
    assert {tuple(one["allowed"]) for one in sources.values()} == {()}
    assert all(one["url"].startswith("https://") for one in sources.values())


def test_a_child_does_not(browser: TestClient, provider: FakeProvider) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    enter(browser, family, add(browser, family, "Leo"))
    refused = browser.get(SOURCES)
    assert (refused.status_code, refused.json()["code"]) == (403, "adult_only")
