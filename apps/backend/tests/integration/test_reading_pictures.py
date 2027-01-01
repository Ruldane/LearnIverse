"""The picture of a page, from the worker that writes it once to the adult who sees it."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.fakes.extractor import PICTURE, FakeExtractor
from tests.fakes.oidc import FakeProvider
from tests.fakes.pictures import jpeg
from tests.fakes.visitor import sign_in
from tests.integration.families import Families
from tests.integration.test_briefs import refusal
from tests.integration.test_profiles import SAME_ORIGIN, add, enter
from tests.integration.test_readings import admin, ask, profiles, reading, work
from tests.integration.test_worker_role import FINISH, PAGES, WRITE, families, job

__all__ = ["families", "job", "profiles", "reading"]
COUNT = "SELECT count(*) FROM content.reading_pictures"
DRAW = text("SELECT content.write_picture(:job, :page, :content)")


@pytest.fixture
def pages(browser: TestClient, migrated: str, reading: str) -> str:
    """The address of the pages of a text that was read."""
    told = ask(browser, reading)
    assert work(migrated, FakeExtractor())
    return f"{reading}/{told['id']}/pages"


def test_an_adult_sees_the_page_that_was_drawn(browser: TestClient, pages: str) -> None:
    answer = browser.get(f"{pages}/1/picture")
    assert (answer.status_code, answer.content) == (200, PICTURE)
    assert answer.headers["content-type"] == "image/jpeg"
    assert answer.headers["cache-control"] == "no-store"
    for page in (0, 2, 149):
        assert refusal(browser.get(f"{pages}/{page}/picture")) == (404, "no_picture")
    for wrong in ("-1", "150", "first", "99999999999"):
        assert refusal(browser.get(f"{pages}/{wrong}/picture")) == (422, "invalid_request")


def test_only_the_adults_of_the_family(browser: TestClient, provider: FakeProvider, pages: str) -> None:
    picture, children = f"{pages}/1/picture", pages.split("/profiles/")[0] + "/profiles"
    child, document, which = (pages.split("/")[at] for at in (-6, -4, -2))
    for real, other in ((child, add(browser, children, "Mia")), (document, uuid4()), (which, uuid4())):
        assert refusal(browser.get(picture.replace(real, str(other)))) == (404, "no_picture")
    enter(browser, children, child)
    assert refusal(browser.get(picture)) == (403, "adult_only")
    sign_in(browser, provider, "somebody-else")
    assert refusal(browser.get(picture)) == (404, "no_such_profile")
    browser.cookies.clear()
    assert refusal(browser.get(picture)) == (401, "not_signed_in")


def test_it_goes_with_its_document(browser: TestClient, migrated: str, pages: str) -> None:
    assert admin(migrated, COUNT) == [1]
    assert browser.delete(pages.split("/reading/")[0], headers=SAME_ORIGIN).status_code == 204
    assert admin(migrated, COUNT) == [0]


def test_a_document_erased_meanwhile_leaves_no_picture(
    browser: TestClient, migrated: str, reading: str
) -> None:
    ask(browser, reading)
    extractor = FakeExtractor()
    extractor.meanwhile = lambda: browser.delete(reading.removesuffix("/reading"), headers=SAME_ORIGIN)
    assert work(migrated, extractor)
    assert admin(migrated, COUNT) == [0]
    assert admin(migrated, "SELECT failure FROM ops.jobs") == ["document_gone"]


def test_it_is_written_once_before_the_text_and_with_the_job_that_ends(families: Families, job: UUID) -> None:
    def draw(page: int, *who: UUID, asked: object = job) -> None:
        with families.worker(*who) as worker:
            worker.execute(DRAW, {"job": asked, "page": page, "content": PICTURE})

    ana = (families.ana, families.anas)
    draw(0, *ana)
    assert families.admin(COUNT) == [0], "the job is not finished"
    with families.worker(*ana) as worker:
        worker.execute(FINISH, {"job": job, "attempt": 1})
        worker.execute(DRAW, {"job": job, "page": 0, "content": PICTURE})
    [waiting] = families.admin("SELECT id FROM ops.jobs WHERE state = 'queued'")
    for who, asked in (
        ((families.ben, families.bens), job),
        ((families.ben, families.anas), job),
        ((families.ben, families.bens), waiting),
        ((), job),
    ):
        draw(1, *who, asked=asked)
    join = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :ben, 'guardian')"
    families.admin(join, space=families.anas, ben=families.ben)
    draw(1, families.ben, families.anas)
    assert families.admin("SELECT page FROM content.reading_pictures") == [0], "added by somebody else"
    with pytest.raises(DBAPIError):
        draw(0, *ana)
    with families.worker(*ana) as worker:
        assert worker.execute(WRITE, {"job": job, "pages": PAGES}).scalar_one()
    draw(1, *ana)
    assert families.admin("SELECT page FROM content.reading_pictures") == [0], "added after the text"


@pytest.mark.parametrize(
    ("page", "content"),
    [(-1, PICTURE), (150, PICTURE), (0, b""), (0, b"<svg/>"), (0, jpeg() + bytes(5_000_000))],
    ids=["before", "after", "empty", "svg", "heavy"],
)
def test_the_table_refuses_what_is_not_the_picture_of_a_page(
    families: Families, job: UUID, page: int, content: bytes
) -> None:
    with pytest.raises(DBAPIError, match="check constraint"):  # noqa: SIM117
        with families.worker(families.ana, families.anas) as worker:
            worker.execute(FINISH, {"job": job, "attempt": 1})
            worker.execute(DRAW, {"job": job, "page": page, "content": content})


def test_only_an_adult_of_the_family_finds_it_and_nobody_changes_it(families: Families, job: UUID) -> None:
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job, "attempt": 1})
        worker.execute(DRAW, {"job": job, "page": 0, "content": PICTURE})
        worker.execute(WRITE, {"job": job, "pages": PAGES})
    [child] = families.admin("SELECT id FROM learn.profiles WHERE workspace_id = :s", s=families.anas)
    assert isinstance(child, UUID)
    for who, seen in (
        ((families.ana, families.anas), 1),
        ((families.ana, families.anas, child), 0),
        ((families.ben, families.anas), 0),
        ((families.ben, families.bens), 0),
        ((), 0),
    ):
        with families.api(*who) as api:
            assert api.execute(text(COUNT)).scalar_one() == seen
    for attack in (
        "UPDATE content.reading_pictures SET page = 1",
        "DELETE FROM content.reading_pictures",
        "INSERT INTO content.reading_pictures SELECT workspace_id, reading_id, 1, content"
        " FROM content.reading_pictures",
        "SELECT content.write_picture(uuidv7(), 0, 'x')",
    ):
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            families.api(families.ana, families.anas) as api,
        ):
            api.execute(text(attack))
