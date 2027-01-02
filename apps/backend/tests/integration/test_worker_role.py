"""What the role of the worker reaches, tried with the role itself and no code in between."""

import json
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.migrations import upgrade
from tests.fakes.pictures import PDF
from tests.integration.conftest import connect
from tests.integration.families import Families

OURS = "n.nspname NOT LIKE 'pg\\_%' AND n.nspname NOT IN ('information_schema', 'public')"
OPEN = text("SELECT kind, content FROM content.open_document(:job, :attempt)")
WRITE = text("SELECT content.write_reading(:job, cast(:pages AS jsonb))")
CLAIM = text("SELECT id, attempt FROM ops.claim_job(ARRAY['read_document'], 60)")
FINISH = text("SELECT ops.finish_job(:job, :attempt)")
ASK = """
    WITH new AS (SELECT uuidv7() AS id)
    INSERT INTO content.readings (workspace_id, id, document_id, job_id)
    SELECT d.workspace_id, new.id, d.id, ops.ask_job('read_document', new.id)
    FROM content.documents AS d, new RETURNING job_id
"""
ADD = """
    INSERT INTO content.documents (workspace_id, profile_id, digest, kind, content)
    SELECT workspace_id, id, repeat('a', 64), 'application/pdf', :content FROM learn.profiles RETURNING id
"""
PAGES = json.dumps([[{"text": "Bonjour"}]])


@pytest.fixture
def families(migrated: str) -> Families:
    """Ana and Ben have a child with a document, and both asked for its text."""
    both = Families(migrated)
    for person, space in ((both.ana, both.anas), (both.ben, both.bens)):
        with both.api(person, space) as api:
            child = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'Leo')"
            api.execute(text(child), {"space": space})
            api.execute(text(ADD), {"content": PDF + str(space).encode()})
            assert api.execute(text(ASK)).scalar_one()
    return both


@pytest.fixture
def job(families: Families) -> UUID:
    """The one of Ana, claimed."""
    with families.worker() as worker:
        row = worker.execute(CLAIM).one()
    assert row.attempt == 1
    job: UUID = row.id
    return job


def test_it_has_no_right_on_any_table(migrated: str) -> None:
    query = f"""
        SELECT n.nspname || '.' || c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE {OURS} AND c.relkind IN ('r', 'p', 'v', 'm', 'f') AND (
            has_table_privilege('learniverse_worker', c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE')
            OR has_any_column_privilege('learniverse_worker', c.oid, 'SELECT, INSERT, UPDATE'))
    """
    with connect("learniverse_owner", migrated).connect() as owner:
        assert owner.execute(text(query)).scalars().all() == []


def test_it_has_its_own_functions_and_the_api_has_none_of_them(migrated: str) -> None:
    query = text(f"""
        SELECT n.nspname || '.' || p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE {OURS} AND has_function_privilege(:role, p.oid, 'EXECUTE')
    """)
    with connect("learniverse_owner", migrated).connect() as owner:
        its = set(owner.execute(query, {"role": "learniverse_worker"}).scalars())
        of_the_api = set(owner.execute(query, {"role": "learniverse_app"}).scalars())
    assert its == {
        "ops.claim_job",
        "ops.hold_job",
        "ops.finish_job",
        "ops.give_up_job",
        "ops.open_call",
        "ops.close_call",
        "ops.next_alert",
        "ops.alert_left",
        "content.open_document",
        "content.open_import",
        "content.keep_import",
        "content.open_draft",
        "content.write_draft",
        "content.keep_draft",
        "content.write_picture",
        "content.write_reading",
        "search.open_pages",
        "search.write_meaning",
        "sources.next_look",
        "sources.keep_look",
    }
    assert "ops.ask_job" in of_the_api
    assert its & of_the_api == set()


def test_it_opens_the_document_of_the_job_that_it_holds(families: Families, job: UUID) -> None:
    with families.worker(families.ana, families.anas) as worker:
        row = worker.execute(OPEN, {"job": job, "attempt": 1}).one()
    assert (row.kind, row.content) == ("application/pdf", PDF + str(families.anas).encode())


def test_it_opens_nothing_else(families: Families, job: UUID) -> None:
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    [waiting] = families.admin("SELECT id FROM ops.jobs WHERE state = 'queued'")
    [child] = families.admin("SELECT id FROM learn.profiles WHERE workspace_id = :anas", anas=anas)
    assert isinstance(child, UUID)
    [document] = families.admin("SELECT id FROM content.documents WHERE workspace_id = :anas", anas=anas)
    for who, asked, attempt in (
        ((), job, 1),
        ((ben, bens), job, 1),
        ((ben, anas), job, 1),
        ((ana, anas, child), job, 1),
        ((ana, anas), job, 2),
        ((ana, anas), document, 1),
        ((ben, bens), waiting, 0),
        ((ben, bens), waiting, 1),
    ):
        with families.worker(*who) as worker:
            assert worker.execute(OPEN, {"job": asked, "attempt": attempt}).all() == [], (who, attempt)
    families.admin("UPDATE iam.memberships SET revoked_at = now() WHERE user_id = :ana", ana=ana)
    with families.worker(ana, anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == []


def test_it_acts_for_who_asked_and_not_for_the_other_adult(families: Families, job: UUID) -> None:
    """Both belong to the family, and both may read. The job still has one person."""
    add = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :ben, 'guardian')"
    families.admin(add, space=families.anas, ben=families.ben)
    with families.worker(families.ben, families.anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == []
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job, "attempt": 1})
    with families.worker(families.ben, families.anas) as worker:
        assert not worker.execute(WRITE, {"job": job, "pages": PAGES}).scalar_one()


def test_a_finished_job_opens_nothing_more(families: Families, job: UUID) -> None:
    with families.worker(families.ana, families.anas) as worker:
        assert worker.execute(FINISH, {"job": job, "attempt": 1}).scalar_one()
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == []


def test_it_writes_once_and_only_with_the_job_that_it_finishes(families: Families, job: UUID) -> None:
    [waiting] = families.admin("SELECT id FROM ops.jobs WHERE state = 'queued'")
    with families.worker(families.ana, families.anas) as worker:
        assert not worker.execute(WRITE, {"job": job, "pages": PAGES}).scalar_one(), "not finished"
        worker.execute(FINISH, {"job": job, "attempt": 1})
        assert not worker.execute(WRITE, {"job": waiting, "pages": PAGES}).scalar_one()
        assert worker.execute(WRITE, {"job": job, "pages": PAGES}).scalar_one()
        assert not worker.execute(WRITE, {"job": job, "pages": "[[]]"}).scalar_one(), "twice"
    with families.worker(families.ben, families.bens) as worker:
        assert not worker.execute(WRITE, {"job": job, "pages": "[[]]"}).scalar_one()
    written = families.admin("SELECT pages::text FROM content.readings WHERE pages IS NOT NULL")
    assert written == [json.dumps(json.loads(PAGES))]


@pytest.mark.parametrize("pages", ["[]", "{}", '"text"', "null", json.dumps([[]] * 151)])
def test_pages_are_a_list_of_1_to_150(families: Families, job: UUID, pages: str) -> None:
    with pytest.raises(DBAPIError), families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job, "attempt": 1})
        worker.execute(WRITE, {"job": job, "pages": pages})


@pytest.mark.parametrize(
    "attack",
    [
        "UPDATE content.readings SET pages = '[[]]'",
        "DELETE FROM content.readings",
        "INSERT INTO content.readings (workspace_id, id, document_id, job_id, pages)"
        " SELECT workspace_id, uuidv7(), document_id, job_id, '[[]]' FROM content.readings",
        "SELECT content.open_document(uuidv7(), 1)",
        "SELECT content.write_reading(uuidv7(), '[[]]')",
    ],
)
def test_the_api_cannot_write_the_text_of_a_page(families: Families, attack: str) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(text(attack))


def test_others_find_no_reading(families: Families, job: UUID) -> None:
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job, "attempt": 1})
        worker.execute(WRITE, {"job": job, "pages": PAGES})
    [child] = families.admin("SELECT id FROM learn.profiles WHERE workspace_id = :s", s=families.anas)
    assert isinstance(child, UUID)
    count = text("SELECT count(*) FROM content.readings WHERE pages IS NOT NULL")
    state = text("SELECT count(*) FROM ops.job_state(:job)")
    for who, seen in (
        ((families.ana, families.anas), 1),
        ((families.ana, families.anas, child), 0),
        ((families.ben, families.anas), 0),
        ((families.ben, families.bens), 0),
        ((), 0),
    ):
        with families.api(*who) as api:
            assert api.execute(count).scalar_one() == seen
            assert api.execute(state, {"job": job}).scalar_one() == seen


def test_an_adult_does_not_learn_what_a_child_asked_for(families: Families) -> None:
    [child] = families.admin("SELECT id FROM learn.profiles WHERE workspace_id = :s", s=families.anas)
    assert isinstance(child, UUID)
    with families.api(families.ana, families.anas, child) as api:
        its = api.execute(text("SELECT ops.ask_job('something', uuidv7())")).scalar_one()
    with families.api(families.ana, families.anas) as api:
        assert api.execute(text("SELECT state FROM ops.job_state(:job)"), {"job": its}).all() == []


def test_nobody_hangs_a_reading_on_the_document_of_another_family(families: Families) -> None:
    [bens] = families.admin("SELECT id FROM content.documents WHERE workspace_id = :s", s=families.bens)
    add = text("""
        INSERT INTO content.readings (workspace_id, id, document_id, job_id)
        VALUES (:space, uuidv7(), :document, ops.ask_job('read_document', :target))
    """)
    for space in (families.anas, families.bens):
        with pytest.raises(DBAPIError), families.api(families.ana, families.anas) as api:
            api.execute(add, {"space": space, "document": bens, "target": uuid4()})


def test_without_the_new_role_the_migration_says_what_to_do(database: str) -> None:
    """An installation that existed before. Nothing is changed, and the reason is clear."""
    admin = connect("postgres", database)
    with admin.begin() as connection:
        connection.execute(text("ALTER ROLE learniverse_worker RENAME TO somebody_else"))
    try:
        with pytest.raises(Exception, match=r"infra/db/roles\.sql"):
            upgrade(connect("learniverse_owner", database))
    finally:
        with admin.begin() as connection:
            connection.execute(text("ALTER ROLE somebody_else RENAME TO learniverse_worker"))
    upgrade(connect("learniverse_owner", database))
