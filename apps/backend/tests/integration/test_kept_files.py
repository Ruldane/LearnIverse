"""A file that was made serves again, for a day, and never gives an answer key to a child."""

import asyncio
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.exports.adapters.files import PostgresFiles
from tests.fakes.oidc import FakeProvider
from tests.fakes.renderer import FakeRenderer
from tests.fakes.visitor import sign_in
from tests.integration.conftest import url
from tests.integration.families import Families
from tests.integration.test_profiles import add, enter, open_family
from tests.integration.test_worksheets import KEY, SHEET

ASKED = {"locale": "en", "paper": "a4"}
KEPT = text("SELECT adults_only FROM exports.files ORDER BY adults_only")
ADD = "INSERT INTO exports.files (digest, adults_only, content) VALUES ('{}', {}, '{}')"
LEO = UUID("019b0000-0000-7000-8000-000000000001")


def pdf(browser: TestClient, address: str) -> tuple[int, bytes]:
    answer = browser.get(f"{address}/pdf", params=ASKED)
    return answer.status_code, answer.content


def test_everybody_shares_the_sheet_and_adults_the_key(
    browser: TestClient, provider: FakeProvider, renderer: FakeRenderer
) -> None:
    sign_in(browser, provider, "somebody-else")
    first = pdf(browser, SHEET), pdf(browser, KEY)
    sign_in(browser, provider)
    renderer.stopped = True
    assert (pdf(browser, SHEET), pdf(browser, KEY)) == first
    assert first == ((200, b"%PDF-1.4 worksheet"), (200, b"%PDF-1.4 answers"))
    family = open_family(browser)
    enter(browser, family, add(browser, family, "Leo"))
    assert pdf(browser, SHEET) == first[0]
    assert pdf(browser, KEY)[0] == 403
    assert len(renderer.received) == 2


def test_after_a_day_the_file_is_made_again(
    browser: TestClient, provider: FakeProvider, renderer: FakeRenderer, migrated: str
) -> None:
    sign_in(browser, provider)
    pdf(browser, SHEET)
    families = Families(migrated)
    families.admin("UPDATE exports.files SET made_at = now() - interval '23 hours'")
    pdf(browser, SHEET)
    assert len(renderer.received) == 1
    families.admin("UPDATE exports.files SET made_at = now() - interval '25 hours'")
    pdf(browser, SHEET)
    assert len(renderer.received) == 2
    pdf(browser, SHEET)
    assert len(renderer.received) == 2
    assert families.admin("SELECT made_at > now() - interval '1 hour' FROM exports.files") == [True]


def test_postgresql_hides_a_kept_key_from_a_child_and_everything_from_nobody(migrated: str) -> None:
    families = Families(migrated)
    for digest, adults_only in (("a" * 64, "true"), ("b" * 64, "false")):
        families.admin(ADD.format(digest, adults_only, "%PDF-1.4"))
    with families.api(families.ana) as adult:
        assert adult.execute(KEPT).scalars().all() == [False, True]
    with families.api(families.ana, families.anas, LEO) as child:
        assert child.execute(KEPT).scalars().all() == [False]
    with families.api() as nobody:
        assert nobody.execute(KEPT).scalars().all() == []


@pytest.mark.parametrize(
    ("child", "statement", "error"),
    [
        (LEO, ADD.format("a" * 64, "true", "%PDF-1.4"), "row-level security"),
        (None, "UPDATE exports.files SET content = '%PDF-other'", "permission denied"),
        (None, "TRUNCATE exports.files", "permission denied"),
        (
            None,
            "INSERT INTO exports.files (digest, adults_only, content, made_at)"
            " VALUES ('x', false, '%PDF-', now() + interval '1 year')",
            "permission denied",
        ),
    ],
    ids=["a child keeps a key", "change", "empty", "never old"],
)
def test_what_the_application_cannot_do(
    migrated: str, child: UUID | None, statement: str, error: str
) -> None:
    families = Families(migrated)
    with (
        pytest.raises(ProgrammingError, match=error),
        families.api(families.ana, families.anas, child) as api,
    ):
        api.execute(text(statement))


def test_a_recent_file_cannot_be_erased(migrated: str) -> None:
    families = Families(migrated)
    families.admin(ADD.format("a" * 64, "false", "%PDF-1.4"))
    with families.api(families.ana) as api:
        assert api.execute(text("DELETE FROM exports.files")).rowcount == 0


def test_two_people_who_keep_the_same_file_at_the_same_moment(migrated: str) -> None:
    families = Families(migrated)

    async def both() -> None:
        engine = async_engine(url("learniverse_app", migrated))
        files = PostgresFiles(Transactions(engine))
        people = (Actor(families.ana), Actor(families.ben))
        try:
            await asyncio.gather(
                *(files.keep(who, "a" * 64, b"%PDF-1.4", adults_only=False) for who in people)
            )
            assert [await files.find(who, "a" * 64) for who in people] == [b"%PDF-1.4"] * 2
        finally:
            await engine.dispose()

    asyncio.run(both())


@pytest.mark.parametrize(
    ("digest", "content"),
    [("Leo", "%PDF-1.4"), ("a" * 64, "<html>"), ("a" * 64, ""), ("a" * 64, "%PDF-" + "0" * 5_000_000)],
    ids=["a name", "a page", "nothing", "too large"],
)
def test_only_a_pdf_under_a_digest_is_kept(migrated: str, digest: str, content: str) -> None:
    families = Families(migrated)
    with pytest.raises(IntegrityError, match="check constraint"), families.api(families.ana) as api:
        api.execute(text(ADD.format(digest, "false", content)))
