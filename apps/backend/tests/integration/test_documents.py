"""The documents of one child, through HTTP and in the table itself."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.shelf import PostgresShelf
from learniverse.modules.ingest.public import Document, Examined, NoRoom
from tests.fakes.oidc import FakeProvider
from tests.fakes.pictures import HOME, PDF, exif, jpeg, png
from tests.fakes.visitor import sign_in
from tests.integration.conftest import url
from tests.integration.families import Families
from tests.integration.test_briefs import refusal
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

MB = 1_000_000


@pytest.fixture
def profiles(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def leo(browser: TestClient, profiles: str) -> str:
    return f"{profiles}/{add(browser, profiles, 'Leo')}/documents"


def send(browser: TestClient, documents: str, content: bytes, kind: str = "image/jpeg") -> Response:
    return browser.post(documents, content=content, headers={**SAME_ORIGIN, "Content-Type": kind})


def big_pdf(size: int, name: int = 0) -> bytes:
    return PDF[:9] + str(name).encode().ljust(size - len(PDF), b"0") + PDF[9:]


def test_a_document_is_kept_listed_given_back_and_erased(browser: TestClient, leo: str) -> None:
    assert browser.get(leo).json() == []
    photo = send(browser, leo, jpeg(40, 30, exif()))
    assert photo.status_code == 201, photo.text
    seen = photo.json()
    assert (seen["kind"], seen["width"], seen["height"]) == ("image/jpeg", 30, 40)
    paper = send(browser, leo, PDF, "application/pdf").json()
    assert (paper["size"], paper["width"]) == (len(PDF), None)
    assert browser.get(leo).json() == [paper, seen], "the newest first"
    back = browser.get(f"{leo}/{seen['id']}/content")
    assert len(back.content) == seen["size"]
    assert HOME not in back.content
    assert back.headers["content-type"] == "image/jpeg"
    assert back.headers["content-disposition"] == f'attachment; filename="learniverse-{seen["id"]}.jpg"'
    assert back.headers["cache-control"] == "no-store"
    for _ in range(2):
        assert browser.delete(f"{leo}/{seen['id']}", headers=SAME_ORIGIN).status_code == 204
    assert refusal(browser.get(f"{leo}/{seen['id']}/content")) == (404, "no_such_document")
    assert browser.get(leo).json() == [paper]


def test_the_same_file_sent_twice_is_one_document_for_each_child(
    browser: TestClient, profiles: str, leo: str
) -> None:
    with ThreadPoolExecutor(3) as pool:
        sent = list(pool.map(lambda _: send(browser, leo, png(), "image/png"), range(3)))
    assert {answer.status_code for answer in sent} <= {201, 503}
    first = send(browser, leo, png(), "image/png").json()
    assert browser.get(leo).json() == [first]
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}/documents"
    other = send(browser, mia, png(), "image/png").json()
    assert other["id"] != first["id"]
    assert [browser.get(child).json() for child in (leo, mia)] == [[first], [other]]


@pytest.mark.parametrize(
    ("content", "kind", "expected"),
    [
        (png(), "image/jpeg", (415, "not_that_type")),
        (b"<html>", "text/html", (415, "unknown_type")),
        (b"My words", "text/plain", (415, "unknown_type")),
        (b"RIFF....WEBP", "image/webp", (415, "unknown_type")),
        (jpeg()[:-2], "image/jpeg", (422, "unreadable")),
        (jpeg(9000, 9000), "image/jpeg", (413, "too_many_points")),
        (jpeg(40, 30, after=bytes(15 * MB)), "image/jpeg", (413, "too_large")),
        (big_pdf(50 * MB + 1), "application/pdf", (413, "too_large")),
    ],
    ids=["lies", "html", "text", "webp", "cut", "points", "photo", "pdf"],
)
def test_what_is_refused_leaves_nothing(
    browser: TestClient, leo: str, content: bytes, kind: str, expected: tuple[int, str]
) -> None:
    assert refusal(send(browser, leo, content, kind)) == expected
    assert browser.get(leo).json() == []


def test_the_size_is_counted_when_nobody_says_it(browser: TestClient, leo: str) -> None:
    pieces = iter([jpeg(), *[bytes(MB)] * 15])
    headers = {**SAME_ORIGIN, "Content-Type": "image/jpeg"}
    assert refusal(browser.post(leo, content=pieces, headers=headers)) == (413, "too_large")


def test_a_family_has_a_limit(browser: TestClient, profiles: str, leo: str) -> None:
    for name in range(5):
        assert send(browser, leo, big_pdf(50 * MB, name), "application/pdf").status_code == 201
    assert send(browser, leo, big_pdf(40 * MB), "application/pdf").status_code == 201
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}/documents"
    assert refusal(send(browser, mia, big_pdf(11 * MB), "application/pdf")) == (409, "no_room")
    assert send(browser, leo, big_pdf(50 * MB, 1), "application/pdf").status_code == 201, "already there"
    assert send(browser, mia, big_pdf(9 * MB), "application/pdf").status_code == 201


def test_only_the_adults_of_the_family(browser: TestClient, provider: FakeProvider, leo: str) -> None:
    document = send(browser, leo, jpeg()).json()["id"]
    profiles, child = leo.split("/profiles/")[0] + "/profiles", leo.split("/")[-2]
    one = f"{leo}/{document}"

    def attempts() -> list[tuple[int, str]]:
        return [
            refusal(browser.get(leo)),
            refusal(send(browser, leo, png(), "image/png")),
            refusal(browser.get(f"{one}/content")),
            refusal(browser.delete(one, headers=SAME_ORIGIN)),
        ]

    enter(browser, profiles, child)
    assert attempts() == [(403, "adult_only")] * 4
    sign_in(browser, provider, "somebody-else")
    assert attempts() == [(404, "no_such_profile")] * 4
    browser.cookies.clear()
    assert attempts() == [(401, "not_signed_in")] * 4
    sign_in(browser, provider)
    assert [one["id"] for one in browser.get(leo).json()] == [document]
    other = f"{profiles}/{add(browser, profiles, 'Mia')}/documents/{document}"
    assert refusal(browser.get(f"{other}/content")) == (404, "no_such_document")
    assert browser.delete(other, headers=SAME_ORIGIN).status_code == 204
    assert len(browser.get(leo).json()) == 1, "erased through a brother or sister"
    assert refusal(browser.post(leo, content=jpeg(), headers={"Content-Type": "image/jpeg"})) == (
        403,
        "foreign_origin",
    )


def test_nothing_of_a_document_is_in_the_log(
    browser: TestClient, leo: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, "learniverse")
    secret = png(after=b"Leo Martin, 12 street")
    refused = send(browser, leo, secret, "image/jpeg")
    send(browser, leo, secret, "image/png")
    assert "Martin" not in caplog.text + refused.text


class TestTheDatabaseAlone:
    """With the role of the API, and no code in between."""

    ADD = """
        INSERT INTO content.documents (workspace_id, profile_id, digest, kind, content)
        VALUES (:space, :child, :digest, :kind, :content) RETURNING id
    """

    @pytest.fixture
    def families(self, migrated: str) -> Families:
        return Families(migrated)

    def child(self, families: Families, space: UUID) -> UUID:
        with families.api(families.ana if space == families.anas else families.ben, space) as connection:
            query = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :name) RETURNING id"
            who: UUID = connection.execute(
                text(query), {"space": space, "name": uuid4().hex[:9]}
            ).scalar_one()
            return who

    def values(self, space: UUID, child: UUID, **other: object) -> dict[str, object]:
        kept = {"digest": "a" * 64, "kind": "application/pdf", "content": PDF}
        return {"space": space, "child": child, **kept, **other}

    def test_others_find_nothing_and_change_nothing(self, families: Families) -> None:
        leo, zoe = self.child(families, families.anas), self.child(families, families.bens)
        with families.api(families.ana, families.anas) as connection:
            connection.execute(text(self.ADD), self.values(families.anas, leo))
        others = [
            (families.ana, families.anas, leo),
            (families.ben, families.bens, None),
            (families.ben, families.anas, None),
            (None, families.anas, None),
        ]
        for person, space, acting in others:
            with families.api(person, space, acting) as connection:
                assert connection.execute(text("SELECT count(*) FROM content.documents")).scalar_one() == 0
                assert connection.execute(text("DELETE FROM content.documents")).rowcount == 0
            with pytest.raises(DBAPIError), families.api(person, space, acting) as connection:
                connection.execute(text(self.ADD), self.values(families.anas, leo, digest="b" * 64))
        with pytest.raises(DBAPIError), families.api(families.ana, families.anas) as connection:
            connection.execute(text(self.ADD), self.values(families.anas, zoe))
        assert families.admin("SELECT count(*) FROM content.documents") == [1]

    @pytest.mark.parametrize("limit", [{"most_documents": 1}, {"most_bytes": len(PDF) + 9}], ids=str)
    def test_two_that_arrive_together_do_not_share_the_last_place(
        self, families: Families, limit: dict[str, int]
    ) -> None:
        leo = self.child(families, families.anas)

        async def together() -> list[Document | BaseException]:
            engine = async_engine(url("learniverse_app", families.database))
            shelf = PostgresShelf(Transactions(engine), **limit)
            ana = Actor(families.ana, families.anas)
            files = [Examined("application/pdf", big_pdf(len(PDF) + 1, n), f"{n}" * 64) for n in range(5)]
            sent = [shelf.add(ana, leo, one) for one in files]
            try:
                return await asyncio.gather(*sent, return_exceptions=True)
            finally:
                await engine.dispose()

        kept = asyncio.run(together())
        assert [type(one) for one in kept if type(one) is not NoRoom] == [Document], kept

    def test_the_documents_go_with_the_child(self, families: Families) -> None:
        leo = self.child(families, families.anas)
        with families.api(families.ana, families.anas) as connection:
            connection.execute(text(self.ADD), self.values(families.anas, leo))
        families.admin("DELETE FROM learn.profiles WHERE id = :leo", leo=leo)
        assert families.admin("SELECT count(*) FROM content.documents") == [0]

    @pytest.mark.parametrize(
        "wrong",
        [
            {"kind": "text/html"},
            {"kind": "image/jpeg"},
            {"content": b"<html>"},
            {"kind": "text/plain", "content": b""},
            {"kind": "text/plain", "content": b"a\x00"},
            {"kind": "text/plain", "content": b"\xff"},
            {"kind": "text/plain", "content": b"a" * (MB + 1)},
            {"digest": "holiday.jpg"},
            {"content": big_pdf(50 * MB + 1)},
        ],
        ids=["type", "other type", "html", "empty", "zero", "letters", "long", "name", "large"],
    )
    def test_what_the_table_refuses(self, families: Families, wrong: dict[str, object]) -> None:
        leo = self.child(families, families.anas)
        with pytest.raises(DBAPIError), families.api(families.ana, families.anas) as connection:
            connection.execute(text(self.ADD), self.values(families.anas, leo, **wrong))

    @pytest.mark.parametrize("change", ["content = 'x'", "profile_id = uuidv7()", "added_at = now()"])
    def test_a_kept_document_does_not_change(self, families: Families, change: str) -> None:
        with pytest.raises(DBAPIError, match="permission denied"), families.api(families.ana) as connection:
            connection.execute(text(f"UPDATE content.documents SET {change}"))
