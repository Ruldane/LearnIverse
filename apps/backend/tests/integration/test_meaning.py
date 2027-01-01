"""An adult finds a page of one child by its meaning, through HTTP. The encoder is a fake."""

import asyncio
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from learniverse.adapters.postgres.connection import async_engine
from learniverse.entrypoints.worker import create_reader_of_meaning
from tests.fakes.encoder import FakeEncoder
from tests.integration.conftest import url
from tests.integration.test_profiles import SAME_ORIGIN, add
from tests.integration.test_readings import admin, profiles
from tests.integration.test_search import correct, keep, leo, read, search

__all__ = ["leo", "profiles"]
TART = ["Exercice 2.", "Il faut couper une tarte en six."]
RIVER = ["Où va la rivière ?"]


@pytest.fixture
def encoder() -> FakeEncoder:
    return FakeEncoder(stopped=False)


def understand(database: str, encoder: FakeEncoder) -> int:
    """The real worker, with its own role, until nothing waits. How many jobs it took."""

    async def all_of_them() -> int:
        engine, done = async_engine(url("learniverse_worker", database)), 0
        try:
            while await create_reader_of_meaning(engine, encoder).once():
                done += 1
        finally:
            await engine.dispose()
        return done

    return asyncio.run(all_of_them())


def told(browser: TestClient, documents: str, words: str) -> dict[str, Any]:
    answer = search(browser, documents, words)
    assert answer.status_code == 200, answer.text
    said: dict[str, Any] = answer.json()
    return said


def perhaps(browser: TestClient, documents: str, words: str) -> list[tuple[str, int]]:
    return [(page["document_id"], page["page"]) for page in told(browser, documents, words)["perhaps"]]


def test_a_page_is_found_by_other_words(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, RIVER, TART)
    assert understand(migrated, encoder) == 1, "one job for the pages that were read together"
    assert encoder.pages == [RIVER, TART]
    said = told(browser, leo, "partager un gâteau")
    assert encoder.questions == ["partager un gâteau"]
    assert (said["found"], said["by_meaning"], said["not_yet"]) == ([], True, 0)
    best = {"document_id": document, "page": 1, "lines": [{"line": 1, "text": TART[1]}]}
    assert said["perhaps"][0] == best
    assert [page["page"] for page in said["perhaps"]] == [1, 0], "no note says that nothing answers"


def test_the_text_is_there_before_its_meaning(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, TART, RIVER)
    said = told(browser, leo, "tarte")
    assert [page["document_id"] for page in said["found"]] == [document]
    assert (said["perhaps"], said["by_meaning"], said["not_yet"]) == ([], True, 2)
    assert understand(migrated, encoder) == 1, "the question did not ask for it again"
    assert told(browser, leo, "tarte")["not_yet"] == 0


def test_what_holds_the_words_is_not_said_twice(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, ["Un gâteau."], TART)
    understand(migrated, encoder)
    said = told(browser, leo, "gâteau")
    assert [page["page"] for page in said["found"]] == [0]
    assert [(page["document_id"], page["page"]) for page in said["perhaps"]] == [(document, 1)]


def test_three_at_most_the_closest_first_then_the_newest(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    far = read(browser, migrated, leo, ["Le chat du fleuve."])
    old = read(browser, migrated, leo, ["Une tarte."])
    half = read(browser, migrated, leo, ["Une tarte pour le chat."])
    new = read(browser, migrated, leo, ["Une tarte."])
    understand(migrated, encoder)
    assert perhaps(browser, leo, "gâteau") == [(new, 0), (old, 0), (half, 0)]
    assert far


def test_a_page_counts_once_and_shows_its_closest_lines(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    read(browser, migrated, leo, ["Une tarte et un chat.", "Une tarte.", "Un chien."])
    understand(migrated, encoder)
    [page] = told(browser, leo, "gâteau")["perhaps"]
    assert page["lines"] == [{"line": 1, "text": "Une tarte."}]


def test_a_correction_ends_the_old_meaning_at_once(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, TART, RIVER)
    understand(migrated, encoder)
    correct(browser, leo, document, "0/1", "Le chat dort.")
    said = told(browser, leo, "gâteau")
    assert ([page["page"] for page in said["perhaps"]], said["not_yet"]) == ([1], 1)
    encoder.pages.clear()
    assert understand(migrated, encoder) == 1
    assert encoder.pages == [["Exercice 2.", "Le chat dort."]], "the other page is not read again"
    assert perhaps(browser, leo, "animal")[0] == (document, 0)


def test_a_line_that_is_left_out_keeps_the_numbers_of_the_others(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, ["Un chien.", "Un chat.", "Une tarte."])
    correct(browser, leo, document, "0/0", None)
    understand(migrated, encoder)
    assert encoder.pages == [["Un chat.", "Une tarte."]]
    [page] = told(browser, leo, "gâteau")["perhaps"]
    assert page["lines"] == [{"line": 2, "text": "Une tarte."}]


def test_a_correction_made_meanwhile_is_not_lost(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, TART, RIVER)

    def meanwhile() -> None:
        encoder.meanwhile = lambda: None
        correct(browser, leo, document, "0/1", "Le chat dort.")

    encoder.meanwhile = meanwhile
    assert understand(migrated, encoder) == 2
    assert encoder.pages == [TART, RIVER, ["Exercice 2.", "Le chat dort."]]
    assert perhaps(browser, leo, "animal")[0] == (document, 0)
    lines = told(browser, leo, "animal")["perhaps"][0]["lines"]
    assert lines == [{"line": 1, "text": "Le chat dort."}]


def test_a_document_erased_meanwhile_leaves_nothing(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, TART)
    encoder.meanwhile = lambda: browser.delete(f"{leo}/{document}", headers=SAME_ORIGIN)
    assert understand(migrated, encoder) == 1
    assert admin(migrated, "SELECT count(*) FROM search.passages") == [0]
    assert admin(migrated, "SELECT state FROM ops.jobs WHERE kind = 'read_meaning'") == ["completed"]
    kept = read(browser, migrated, leo, TART)
    encoder.meanwhile = lambda: None
    understand(migrated, encoder)
    assert admin(migrated, "SELECT count(*) FROM search.passages") == [2]
    browser.delete(f"{leo}/{kept}", headers=SAME_ORIGIN)
    assert admin(migrated, "SELECT count(*) FROM search.passages") == [0]


def test_without_the_encoder_the_words_are_searched(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, TART)
    understand(migrated, encoder)
    encoder.stopped = True
    said = told(browser, leo, "tarte")
    assert [page["document_id"] for page in said["found"]] == [document]
    assert (said["perhaps"], said["by_meaning"], said["not_yet"]) == ([], False, 0)


def give_up(database: str) -> None:
    """As if the encoder had been stopped for the three attempts."""
    admin(database, "UPDATE ops.jobs SET state = 'failed', attempts = 3 WHERE kind = 'read_meaning'")


def test_one_question_asks_again_for_what_failed(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, TART)
    other = read(browser, migrated, leo, RIVER)
    give_up(migrated)
    assert understand(migrated, encoder) == 0
    for _ in range(3):
        assert told(browser, leo, "gâteau")["not_yet"] == 2
    assert understand(migrated, encoder) == 2, "once for each document"
    assert perhaps(browser, leo, "gâteau") == [(document, 0), (other, 0)]


def test_another_model_reads_every_page_again_and_mixes_nothing(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    document = read(browser, migrated, leo, TART, RIVER)
    understand(migrated, encoder)
    encoder.space = "fake/2"
    said = told(browser, leo, "gâteau")
    assert (said["perhaps"], said["not_yet"]) == ([], 2)
    assert admin(migrated, "SELECT count(*) FROM search.passages") == [0], "nothing of the old one stays"
    assert understand(migrated, encoder) == 1
    assert perhaps(browser, leo, "gâteau") == [(document, 0), (document, 1)]


def test_two_models_are_never_compared(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    """Even if nothing had erased what the other one wrote."""
    read(browser, migrated, leo, TART)
    understand(migrated, encoder)
    admin(
        migrated,
        """
        CREATE OR REPLACE FUNCTION search.ask_meaning(profile uuid, space text) RETURNS void
        LANGUAGE sql AS 'SELECT'
        """,
    )
    encoder.space = "fake/2"
    said = told(browser, leo, "gâteau")
    assert (said["perhaps"], said["not_yet"]) == ([], 1)
    assert admin(migrated, "SELECT count(*) FROM search.passages") == [2]


def test_a_sister_is_never_compared_counted_nor_asked_for(
    browser: TestClient, migrated: str, profiles: str, leo: str, encoder: FakeEncoder
) -> None:
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}/documents"
    of_mia = read(browser, migrated, mia, TART)
    give_up(migrated)
    said = told(browser, leo, "gâteau")
    assert (said["perhaps"], said["not_yet"]) == ([], 0)
    assert understand(migrated, encoder) == 0
    assert told(browser, mia, "gâteau")["not_yet"] == 1
    understand(migrated, encoder)
    of_leo = read(browser, migrated, leo, RIVER)
    understand(migrated, encoder)
    assert perhaps(browser, leo, "gâteau") == [(of_leo, 0)]
    assert perhaps(browser, mia, "gâteau") == [(of_mia, 0)]


def test_a_page_without_a_word_is_read_and_never_found(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    read(browser, migrated, leo, [])
    keep(browser, leo)
    understand(migrated, encoder)
    said = told(browser, leo, "gâteau")
    assert (said["perhaps"], said["not_yet"], said["unread"]) == ([], 0, 1)


def test_five_lines_at_most_are_shown(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    read(browser, migrated, leo, [f"Tarte {number}." for number in range(8)])
    understand(migrated, encoder)
    admin(migrated, "UPDATE search.passages SET first_line = 1, last_line = 7")
    [page] = told(browser, leo, "gâteau")["perhaps"]
    assert [line["line"] for line in page["lines"]] == [1, 2, 3, 4, 5]


def test_an_endless_page_is_read_up_to_a_limit(
    browser: TestClient, migrated: str, leo: str, encoder: FakeEncoder
) -> None:
    """The encoder takes 500,000 bytes. The words of a page stop at the same letter."""
    read(browser, migrated, leo, ["a" * 4_999] * 12)
    understand(migrated, encoder)
    assert sum(map(len, encoder.pages[0])) == 50_000
    assert told(browser, leo, "gâteau")["not_yet"] == 0


def test_who_may_not_ask_does_not_reach_the_encoder(
    browser: TestClient, leo: str, encoder: FakeEncoder
) -> None:
    child = leo.split("/")[-2]
    assert search(browser, leo.replace(child, str(uuid4())), "gâteau").status_code == 404
    browser.cookies.clear()
    assert search(browser, leo, "gâteau").status_code == 401
    assert encoder.questions == []
