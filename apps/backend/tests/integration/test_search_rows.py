"""The words of the pages in the table itself: who reaches them, and when they change."""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.migrations import upgrade
from tests.fakes.pictures import PDF
from tests.integration.conftest import connect
from tests.integration.families import Families

LINES = json.dumps([[{"text": "Une tante."}, {"text": "Un gateau."}], []])
ADD = """
    WITH child AS (
        INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'Leo') RETURNING workspace_id, id
    ), document AS (
        INSERT INTO content.documents (workspace_id, profile_id, digest, kind, content)
        SELECT workspace_id, id, repeat('a', 64), 'application/pdf', :content FROM child
        RETURNING workspace_id, id
    ) INSERT INTO content.readings (workspace_id, id, document_id)
    SELECT workspace_id, uuidv7(), id FROM document RETURNING id
"""
READ = "UPDATE content.readings SET pages = cast(:pages AS jsonb) WHERE id = :reading RETURNING id"
CORRECT = """
    INSERT INTO content.corrections (workspace_id, reading_id, page, line, text)
    VALUES (:space, :reading, 0, :line, :text)
"""
SAYS = "SELECT page FROM search.pages WHERE words @@ search.asked(:words, true) ORDER BY page"
ACTING = "SELECT set_config('app.user_id', :who, true), set_config('app.workspace_id', :space, true)"


def add(families: Families, person: UUID, space: UUID) -> UUID:
    """A text that was read, for the child of this person."""
    with connect("postgres", families.database).begin() as admin:
        # The protections stay closed for the owner too: a person must be acting.
        admin.execute(text(ACTING), {"who": str(person), "space": str(space)})
        reading: UUID = admin.execute(text(ADD), {"space": space, "content": PDF}).scalar_one()
        admin.execute(text(READ), {"pages": LINES, "reading": reading})
    return reading


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


@pytest.fixture
def reading(families: Families) -> UUID:
    return add(families, families.ana, families.anas)


def test_only_an_adult_of_the_family_sees_the_words(families: Families, reading: UUID) -> None:
    assert families.admin("SELECT page FROM search.pages ORDER BY page") == [0, 1], "an empty page too"
    [child] = families.admin("SELECT id FROM learn.profiles")
    assert isinstance(child, UUID)
    for who, seen in (
        ((families.ana, families.anas), [0]),
        ((families.ana, families.anas, child), []),
        ((families.ben, families.anas), []),
        ((families.ben, families.bens), []),
        ((families.ana, families.bens), []),
        ((families.ana,), []),
        ((), []),
    ):
        with families.api(*who) as api:
            assert api.execute(text(SAYS), {"words": "tante"}).scalars().all() == seen, who
            lines = "SELECT line FROM search.lines_of(:space, :reading, 0)"
            found = api.execute(text(lines), {"space": families.anas, "reading": reading}).scalars().all()
            assert found == ([0, 1] if seen else []), who


@pytest.mark.parametrize(
    "attack",
    [
        "INSERT INTO search.pages SELECT workspace_id, reading_id, 2, words FROM search.pages",
        "UPDATE search.pages SET words = ''",
        "DELETE FROM search.pages",
    ],
)
def test_the_api_cannot_write_them(families: Families, reading: UUID, attack: str) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(text(attack))


def test_the_worker_cannot_read_them(families: Families, reading: UUID) -> None:
    for attempt in ("SELECT page FROM search.pages", "SELECT search.plain('a')"):
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            families.worker(families.ana, families.anas) as worker,
        ):
            worker.execute(text(attempt))


def test_what_is_privileged_is_known(families: Families) -> None:
    """The triggers, two functions of the worker, and the one that asks for a meaning. All name the family."""
    privileged = families.admin("""
        SELECT proname::text FROM pg_proc WHERE prosecdef AND pronamespace = 'search'::regnamespace
        ORDER BY proname
    """)
    assert privileged == ["ask_meaning", "keep_page", "keep_pages", "open_pages", "write_meaning"]


def test_two_lines_of_a_page_corrected_at_the_same_moment(families: Families, reading: UUID) -> None:
    """The second one waits, then makes the words again with what the first one wrote."""

    def correct(line: int, words: str, *, slow: bool) -> None:
        with families.api(families.ana, families.anas) as api:
            values = {"space": families.anas, "reading": reading, "line": line, "text": words}
            api.execute(text(CORRECT), values)
            deadline = time.monotonic() + 10
            while slow and time.monotonic() < deadline:
                if families.admin("SELECT 1 FROM pg_stat_activity WHERE wait_event_type = 'Lock'"):
                    return
                time.sleep(0.02)
            assert not slow, "nobody waited"

    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(correct, 0, "Une tarte.", slow=True)
        while not families.admin("SELECT 1 FROM pg_stat_activity WHERE state = 'idle in transaction'"):
            time.sleep(0.02)
        second = pool.submit(correct, 1, "Une route.", slow=False)
        first.result(timeout=20)
        second.result(timeout=20)
    with families.api(families.ana, families.anas) as api:
        assert api.execute(text(SAYS), {"words": "tarte route"}).scalars().all() == [0]
        assert api.execute(text(SAYS), {"words": "tante"}).scalars().all() == []
        assert api.execute(text(SAYS), {"words": "gateau"}).scalars().all() == []


def test_a_text_that_was_there_before_is_found(database: str) -> None:
    """With what an adult had corrected, for every family."""
    owner = connect("learniverse_owner", database)
    upgrade(owner, target="0022")
    families = Families(database)
    for person, space in ((families.ana, families.anas), (families.ben, families.bens)):
        reading = add(families, person, space)
        families.admin(CORRECT, space=space, reading=reading, line=0, text="Une tarte.")
    upgrade(owner)
    for person, space in ((families.ana, families.anas), (families.ben, families.bens)):
        with families.api(person, space) as api:
            assert api.execute(text(SAYS), {"words": "tarte gateau"}).scalars().all() == [0]
            assert api.execute(text(SAYS), {"words": "tante"}).scalars().all() == []
    assert families.admin("SELECT count(*) FROM search.pages") == [4]


def test_the_rows_go_with_the_document(families: Families, reading: UUID) -> None:
    families.admin("DELETE FROM content.documents")
    assert families.admin("SELECT count(*) FROM search.pages") == [0]
