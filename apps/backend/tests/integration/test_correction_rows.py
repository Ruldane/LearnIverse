"""Who reaches the corrections, tried on the table itself with the role of the API."""

from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.fakes.pictures import PDF
from tests.integration.families import Families

COUNT = text("SELECT count(*) FROM content.corrections")
CORRECT = text("""
    INSERT INTO content.corrections (workspace_id, reading_id, page, line, text)
    VALUES (:space, :reading, 0, :line, 'private')
""")


@pytest.fixture
def families(migrated: str) -> Families:
    """Ana and Ben have a child with a document that was read. Ana corrected one line."""
    both = Families(migrated)
    for space in (both.anas, both.bens):
        both.admin(
            """
            WITH child AS (
                INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'Leo') RETURNING id
            ), document AS (
                INSERT INTO content.documents (workspace_id, profile_id, digest, kind, content)
                SELECT :space, id, repeat('a', 64), 'application/pdf', :content FROM child RETURNING id
            ) INSERT INTO content.readings (workspace_id, id, document_id)
              SELECT :space, uuidv7(), id FROM document
            """,
            space=space,
            content=PDF,
        )
    with both.api(both.ana, both.anas) as api:
        api.execute(CORRECT, {"space": both.anas, "reading": reading_of(both, both.anas), "line": 0})
    return both


def reading_of(families: Families, space: UUID) -> object:
    [reading] = families.admin("SELECT id FROM content.readings WHERE workspace_id = :s", s=space)
    return reading


def test_only_an_adult_of_the_family_finds_it(families: Families) -> None:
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
            assert api.execute(COUNT).scalar_one() == seen
            changed = api.execute(text("UPDATE content.corrections SET text = text")).rowcount
            assert changed == seen


def test_a_child_or_another_family_adds_none(families: Families) -> None:
    [child] = families.admin("SELECT id FROM learn.profiles WHERE workspace_id = :s", s=families.anas)
    assert isinstance(child, UUID)
    anas = {"space": families.anas, "reading": reading_of(families, families.anas), "line": 1}
    bens = {"space": families.bens, "reading": reading_of(families, families.bens), "line": 1}
    for who, row in (
        ((families.ana, families.anas, child), anas),
        ((families.ben, families.bens), anas),
        ((families.ana, families.anas), bens),
        ((families.ana, families.anas), {**bens, "space": families.anas}),
    ):
        with pytest.raises(DBAPIError), families.api(*who) as api:
            api.execute(CORRECT, row)


@pytest.mark.parametrize(
    "attack",
    [
        "DELETE FROM content.corrections",
        "UPDATE content.corrections SET line = 2",
        "UPDATE content.corrections SET page = 2",
        "UPDATE content.corrections SET reading_id = uuidv7()",
    ],
)
def test_a_correction_keeps_its_place(families: Families, attack: str) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(text(attack))


@pytest.mark.parametrize("words", ["''", "repeat('x', 5001)"])
def test_a_line_is_not_empty_and_not_endless(families: Families, words: str) -> None:
    with (
        pytest.raises(DBAPIError, match="check constraint"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(text(f"UPDATE content.corrections SET text = {words}"))
