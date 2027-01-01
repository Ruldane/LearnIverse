"""An adult looks for a page of one child by its words, through HTTP."""

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from learniverse.modules.ingest.public import Line
from tests.fakes.extractor import FakeExtractor
from tests.fakes.oidc import FakeProvider
from tests.fakes.pictures import PDF
from tests.fakes.visitor import sign_in
from tests.integration.test_briefs import refusal
from tests.integration.test_documents import send
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family
from tests.integration.test_readings import ask, profiles, work

__all__ = ["profiles"]
# The encoder is stopped here: tests/integration/test_meaning.py has the other half.
NOTHING = {
    "found": [],
    "more": False,
    "unread": 0,
    "perhaps": [],
    "by_meaning": False,
    "not_yet": 0,
}
CAKE = ["Exercice 4.", "Léa partage un gâteau.", "Combien font 1/6 et 1/8 ?"]


@pytest.fixture
def leo(browser: TestClient, profiles: str) -> str:
    return f"{profiles}/{add(browser, profiles, 'Leo')}/documents"


def keep(browser: TestClient, documents: str) -> str:
    """A new document, without a text. Each one is another file."""
    sent = send(browser, documents, PDF + uuid4().bytes, "application/pdf")
    assert sent.status_code == 201, sent.text
    return str(sent.json()["id"])


def read(browser: TestClient, database: str, documents: str, *pages: list[str]) -> str:
    """A document whose text is this one."""
    document = keep(browser, documents)
    extractor = FakeExtractor()
    extractor.pages = [[Line(line, 0.1, 0.1, 0.5, 0.03, "written", None) for line in page] for page in pages]
    ask(browser, f"{documents}/{document}/reading")
    assert work(database, extractor)
    return document


def search(browser: TestClient, documents: str, words: object) -> Response:
    return browser.post(f"{documents}/search", json={"words": words}, headers=SAME_ORIGIN)


def found(browser: TestClient, documents: str, words: str) -> list[tuple[str, int]]:
    answer = search(browser, documents, words)
    assert answer.status_code == 200, answer.text
    return [(page["document_id"], page["page"]) for page in answer.json()["found"]]


def correct(
    browser: TestClient, documents: str, document: str, at: str, text: str | None, after: str | None = None
) -> str:
    told = browser.get(f"{documents}/{document}/reading").json()
    line = f"{documents}/{document}/reading/{told['id']}/lines/{at}"
    answer = browser.put(line, json={"after": after, "text": text}, headers=SAME_ORIGIN)
    assert answer.status_code == 200, answer.text
    return str(answer.json()["version"])


def test_a_page_is_found_with_the_lines_that_say_it(browser: TestClient, migrated: str, leo: str) -> None:
    document = read(browser, migrated, leo, ["Bonjour."], CAKE)
    answer = search(browser, leo, "gâteau")
    assert answer.headers["cache-control"] == "no-store"
    page = {"document_id": document, "page": 1, "lines": [{"line": 1, "text": "Léa partage un gâteau."}]}
    assert answer.json() == {**NOTHING, "found": [page]}


@pytest.mark.parametrize(
    "words",
    [
        "gateau",
        "GÂTEAUX",
        "partager",
        "un gâteau",
        "1/6",
        "exercice 4",
        "4 gâteau",
        "  Léa\u00a0 gâteau\n",
        "« gâteau »",
        "font-1",
    ],
)
def test_words_are_found_as_a_person_expects(
    browser: TestClient, migrated: str, leo: str, words: str
) -> None:
    document = read(browser, migrated, leo, CAKE)
    assert found(browser, leo, words) == [(document, 0)]


@pytest.mark.parametrize(
    "words", ["tarte", "gâteau tarte", "1/4", "6/1", "16", "exercice 14", "-gâteau tarte", "gât", "%", "_"]
)
def test_other_words_are_not(browser: TestClient, migrated: str, leo: str, words: str) -> None:
    read(browser, migrated, leo, CAKE, ["Une tarte."])
    told = search(browser, leo, words).json()
    if words == "tarte":
        assert [page["page"] for page in told["found"]] == [1]
    else:
        assert told.get("found", []) == []


@pytest.mark.parametrize(
    ("line", "words"),
    [
        ("Une fraction de l\u2019heure", "l'heure"),
        ("Une fraction de l\u2019heure", "heures fractions"),
        ("Apprendre par cœur", "coeur"),
        ("12+7=", "12 + 7"),
        ("12 + 7 = 19", "12+7"),
        ("Lea shares a cake", "sharing"),
        ("Ένα κλάσμα", "κλασμα"),
        ("هذا كسر بسيط", "كسر"),
        ("La moitié : ½", "1/2"),
        ("le long de la route", "de la"),
        ("On mange une tarte.", "on"),
    ],
)
def test_several_languages_and_signs(
    browser: TestClient, migrated: str, leo: str, line: str, words: str
) -> None:
    document = read(browser, migrated, leo, [line])
    assert found(browser, leo, words) == [(document, 0)]


def test_all_the_words_are_on_the_same_page(browser: TestClient, migrated: str, leo: str) -> None:
    document = read(
        browser, migrated, leo, ["Une tarte."], ["Un gâteau."], ["Une tarte.", "Puis", "un gâteau."]
    )
    [page] = search(browser, leo, "tarte gâteau").json()["found"]
    assert (page["document_id"], page["page"]) == (document, 2)
    assert [line["line"] for line in page["lines"]] == [0, 2], "no line has both: each one is shown"


def test_the_lines_that_hold_every_word_are_enough(browser: TestClient, migrated: str, leo: str) -> None:
    read(browser, migrated, leo, ["Le chat.", "Le gâteau.", "Le chien.", "Le rat."])
    [page] = search(browser, leo, "le gâteau").json()["found"]
    assert page["lines"] == [{"line": 1, "text": "Le gâteau."}]


def test_three_lines_at_most_for_a_page(browser: TestClient, migrated: str, leo: str) -> None:
    read(browser, migrated, leo, [f"Gâteau {number}." for number in range(5)])
    [page] = search(browser, leo, "gâteau").json()["found"]
    assert [line["line"] for line in page["lines"]] == [0, 1, 2]


def test_the_page_that_says_it_most_comes_first_then_the_newest(
    browser: TestClient, migrated: str, leo: str
) -> None:
    often = read(browser, migrated, leo, ["Une part, deux parts, trois parts."])
    old = read(browser, migrated, leo, ["Une part."])
    new = read(browser, migrated, leo, ["Une part."])
    assert found(browser, leo, "part") == [(often, 0), (new, 0), (old, 0)]


def test_twenty_pages_then_it_says_that_there_are_more(browser: TestClient, migrated: str, leo: str) -> None:
    read(browser, migrated, leo, *[["Une part."]] * 20)
    told = search(browser, leo, "part").json()
    assert ([page["page"] for page in told["found"]], told["more"]) == (list(range(20)), False)
    read(browser, migrated, leo, ["Une part."])
    told = search(browser, leo, "part").json()
    assert (len(told["found"]), told["more"]) == (20, True)


def test_a_correction_is_found_at_once_and_what_it_replaced_is_not(
    browser: TestClient, migrated: str, leo: str
) -> None:
    document = read(browser, migrated, leo, ["Une tante.", "Une route."], ["Autre page."])
    correct(browser, leo, document, "0/0", "Une tarte.")
    assert found(browser, leo, "tante") == []
    [page] = search(browser, leo, "tarte route").json()["found"]
    assert page["lines"] == [{"line": 0, "text": "Une tarte."}, {"line": 1, "text": "Une route."}]
    correct(browser, leo, document, "0/1", None)
    assert found(browser, leo, "route") == [], "the line is left out"
    assert found(browser, leo, "autre") == [(document, 1)]


def test_a_line_that_is_corrected_twice_is_found_as_it_is_now(
    browser: TestClient, migrated: str, leo: str
) -> None:
    document = read(browser, migrated, leo, ["Une tante."])
    first = correct(browser, leo, document, "0/0", "Une tarte.")
    correct(browser, leo, document, "0/0", "Une carte.", after=first)
    assert found(browser, leo, "carte") == [(document, 0)]
    assert found(browser, leo, "tarte") == []


def test_a_correction_changes_its_own_page_only(browser: TestClient, migrated: str, leo: str) -> None:
    document = read(browser, migrated, leo, ["Une tante.", "Une route."], ["Autre page.", "Une vague."])
    correct(browser, leo, document, "1/0", "Une carte.")
    correct(browser, leo, document, "0/1", "Une poule.")
    [page] = search(browser, leo, "tante poule").json()["found"]
    assert [line["text"] for line in page["lines"]] == ["Une tante.", "Une poule."]
    assert found(browser, leo, "carte vague") == [(document, 1)]


def test_it_counts_what_has_no_text(browser: TestClient, migrated: str, leo: str) -> None:
    assert search(browser, leo, "part").json() == NOTHING
    keep(browser, leo)
    asked = keep(browser, leo)
    ask(browser, f"{leo}/{asked}/reading")
    assert search(browser, leo, "part").json() == {**NOTHING, "unread": 2}
    extractor = FakeExtractor()
    extractor.refuses = "unreadable"
    assert work(migrated, extractor)
    assert search(browser, leo, "part").json()["unread"] == 2
    read(browser, migrated, leo, [])
    assert search(browser, leo, "part").json()["unread"] == 2, "a page without a word was read"


def test_a_brother_or_a_sister_is_never_found_nor_counted(
    browser: TestClient, migrated: str, profiles: str, leo: str
) -> None:
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}/documents"
    of_mia = read(browser, migrated, mia, ["Une part de Mia."])
    keep(browser, mia)
    assert search(browser, leo, "part").json() == NOTHING
    of_leo = read(browser, migrated, leo, ["Une part."])
    assert found(browser, leo, "part") == [(of_leo, 0)]
    assert found(browser, mia, "part") == [(of_mia, 0)]


def test_an_erased_document_is_no_longer_found(browser: TestClient, migrated: str, leo: str) -> None:
    document = read(browser, migrated, leo, CAKE)
    assert browser.delete(f"{leo}/{document}", headers=SAME_ORIGIN).status_code == 204
    assert found(browser, leo, "gâteau") == []


@pytest.mark.parametrize("words", ["?!", "« »", "🍰"])
def test_a_question_without_a_letter_or_a_number(browser: TestClient, leo: str, words: str) -> None:
    assert refusal(search(browser, leo, words)) == (422, "no_words")


@pytest.mark.parametrize("words", ["", "  ", "a" * 201, None, 4, ["part"]])
def test_what_is_not_a_question_is_refused(browser: TestClient, leo: str, words: object) -> None:
    assert refusal(search(browser, leo, words)) == (422, "invalid_request")


def test_a_field_that_nobody_knows_is_refused(browser: TestClient, leo: str) -> None:
    body = {"words": "part", "profile_id": str(uuid4())}
    assert refusal(browser.post(f"{leo}/search", json=body, headers=SAME_ORIGIN)) == (422, "invalid_request")


@pytest.mark.parametrize(
    "words", ["' OR 1=1 --", '"', "a & | ! <-> b", "\x00part", "ﷺ" * 200, "a " * 100, "\\"]
)
def test_strange_questions_change_nothing(browser: TestClient, migrated: str, leo: str, words: str) -> None:
    read(browser, migrated, leo, ["Bonjour."])
    answer = search(browser, leo, words)
    assert answer.status_code in (200, 422), answer.text
    assert answer.json().get("found", []) == []


def test_a_page_with_far_too_many_words_is_still_read(browser: TestClient, migrated: str, leo: str) -> None:
    """Only the first words can be found, and the text is whole."""
    lines = [" ".join(f"mot{line:04}{word:03}" for word in range(450)) for line in range(60)]
    document = read(browser, migrated, leo, lines)
    assert found(browser, leo, "mot0000000") == [(document, 0)]
    assert found(browser, leo, "mot0059449") == []
    told: dict[str, Any] = browser.get(f"{leo}/{document}/reading").json()
    assert told["pages"][0][-1]["text"] == lines[-1]


def test_only_the_adults_of_the_family(
    browser: TestClient, migrated: str, provider: FakeProvider, profiles: str, leo: str
) -> None:
    read(browser, migrated, leo, CAKE)
    foreign = browser.post(f"{leo}/search", json={"words": "gâteau"}, headers={"Origin": "https://evil.test"})
    assert refusal(foreign) == (403, "foreign_origin")
    child = leo.split("/")[-2]
    assert refusal(search(browser, leo.replace(child, str(uuid4())), "gâteau")) == (404, "no_such_profile")
    enter(browser, profiles, child)
    assert refusal(search(browser, leo, "gâteau")) == (403, "adult_only")
    sign_in(browser, provider, "somebody-else")
    assert refusal(search(browser, leo, "gâteau")) == (404, "no_such_profile")
    open_family(browser)
    assert refusal(search(browser, leo, "gâteau")) == (404, "no_such_profile")
    browser.cookies.clear()
    assert refusal(search(browser, leo, "gâteau")) == (401, "not_signed_in")
