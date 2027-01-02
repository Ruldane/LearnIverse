"""What the roles of the worker and of the API reach of an address, tried with the roles themselves."""

from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.fakes.pictures import PDF
from tests.integration.families import Families

CHOOSE = text("INSERT INTO content.web_choices (workspace_id, opens) VALUES (:space, :opens)")
GIVE = text("""
    WITH new AS (SELECT uuidv7() AS id)
    INSERT INTO content.imports (workspace_id, id, profile_id, address, job_id)
    SELECT child.workspace_id, new.id, child.id, 'https://school.example/a',
           ops.ask_job('open_address', new.id)
    FROM learn.profiles AS child, new
""")
CLAIM = text("SELECT id FROM ops.claim_job(ARRAY['open_address'], 60)")
OPEN = text("SELECT address, opens FROM content.open_import(:job, :attempt)")
FINISH = text("SELECT ops.finish_job(:job, 1)")
KEEP = text("""
    SELECT content.keep_import(:job, 'https://school.example/b', repeat('a', 64), 'application/pdf',
                               NULL, NULL, :content, :most, 200)
""")


@pytest.fixture
def families(migrated: str) -> Families:
    """Ana and Ben each opened the door and gave an address for a child."""
    both = Families(migrated)
    for person, space in ((both.ana, both.anas), (both.ben, both.bens)):
        with both.api(person, space) as api:
            child = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'Leo')"
            api.execute(text(child), {"space": space})
            api.execute(CHOOSE, {"space": space, "opens": "given"})
            api.execute(GIVE)
    return both


@pytest.fixture
def job(families: Families) -> UUID:
    """The one of Ana, claimed."""
    with families.worker() as worker:
        job: UUID = worker.execute(CLAIM).scalar_one()
    return job


def child_of(families: Families, space: UUID) -> UUID:
    [child] = families.admin("SELECT id FROM learn.profiles WHERE workspace_id = :s", s=space)
    assert isinstance(child, UUID)
    return child


def test_the_worker_opens_the_address_of_the_job_that_it_holds_only(families: Families, job: UUID) -> None:
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    add = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :ben, 'guardian')"
    families.admin(add, space=anas, ben=ben)
    for who, attempt in (
        ((), 1),
        ((ben, bens), 1),
        ((ben, anas), 1),
        ((ana, anas, child_of(families, anas)), 1),
        ((ana, anas), 2),
    ):
        with families.worker(*who) as worker:
            assert worker.execute(OPEN, {"job": job, "attempt": attempt}).all() == [], who
    with families.worker(ana, anas) as worker:
        found = worker.execute(OPEN, {"job": job, "attempt": 1}).one()
        assert tuple(found) == ("https://school.example/a", "given")


def test_the_door_of_one_family_is_not_the_door_of_another(families: Families, job: UUID) -> None:
    with families.api(families.ben, families.bens) as api:
        api.execute(CHOOSE, {"space": families.bens, "opens": "closed"})
    with families.worker(families.ana, families.anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).one().opens == "given"
    with families.api(families.ana, families.anas) as api:
        api.execute(CHOOSE, {"space": families.anas, "opens": "closed"})
    with families.worker(families.ana, families.anas) as worker:
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).one().opens == "closed"


def test_it_keeps_once_and_only_with_the_job_that_it_finishes(families: Families, job: UUID) -> None:
    told = {"job": job, "content": PDF, "most": len(PDF)}
    with families.worker(families.ana, families.anas) as worker:
        assert worker.execute(KEEP, told).scalar_one() == "import_gone", "not finished"
        worker.execute(FINISH, {"job": job})
        assert worker.execute(OPEN, {"job": job, "attempt": 1}).all() == [], "no longer held"
    for who in (
        (families.ben, families.bens),
        (families.ana, families.anas, child_of(families, families.anas)),
    ):
        with families.worker(*who) as worker:
            assert worker.execute(KEEP, told).scalar_one() == "import_gone"
    with families.worker(families.ana, families.anas) as worker:
        assert worker.execute(KEEP, {**told, "most": len(PDF) - 1}).scalar_one() == "no_room"
        assert worker.execute(KEEP, told).scalar_one() == "kept"
        assert worker.execute(KEEP, told).scalar_one() == "import_gone", "twice"
    assert families.admin("SELECT workspace_id FROM content.documents") == [families.anas]
    assert families.admin("SELECT count(*) FROM content.imports WHERE document_id IS NOT NULL") == [1]


@pytest.mark.parametrize(
    "attack",
    [
        "UPDATE content.imports SET address = 'https://other.example/'",
        "UPDATE content.imports SET document_id = uuidv7()",
        "INSERT INTO content.imports (workspace_id, id, profile_id, address, opened_address, opened_at)"
        " SELECT workspace_id, uuidv7(), profile_id, address, address, now() FROM content.imports",
        "UPDATE content.web_choices SET opens = 'closed'",
        "DELETE FROM content.web_choices",
        "INSERT INTO content.web_choices (workspace_id, opens, chosen_by)"
        " SELECT workspace_id, 'closed', NULL FROM content.web_choices",
        "SELECT content.open_import(uuidv7(), 1)",
        "SELECT content.keep_import(uuidv7(), '', '', '', NULL, NULL, '', 1, 1)",
    ],
)
def test_the_api_cannot_rewrite_where_something_comes_from_or_who_chose(
    families: Families, attack: str
) -> None:
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(text(attack))


@pytest.mark.parametrize("half", ["opened_at = now()", "opened_address = 'https://school.example/b'"])
def test_where_a_document_comes_from_is_whole_or_absent(families: Families, half: str) -> None:
    with pytest.raises(DBAPIError, match="all_or_nothing"):
        families.admin(f"UPDATE content.imports SET {half}")


def test_others_see_and_add_nothing(families: Families) -> None:
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    for who, seen in (
        ((ana, anas), 1),
        ((ana, anas, child_of(families, anas)), 0),
        ((ben, anas), 0),
        ((), 0),
    ):
        with families.api(*who) as api:
            for table in ("imports", "web_choices"):
                assert api.execute(text(f"SELECT count(*) FROM content.{table}")).scalar_one() == seen, who
    for who in ((ben, anas), (ben, bens), (ana, anas, child_of(families, anas))):
        with pytest.raises(DBAPIError, match="row-level security"), families.api(*who) as api:
            api.execute(CHOOSE, {"space": anas, "opens": "closed"})


def test_a_document_never_loses_where_it_comes_from(families: Families, job: UUID) -> None:
    with families.worker(families.ana, families.anas) as worker:
        worker.execute(FINISH, {"job": job})
        worker.execute(KEEP, {"job": job, "content": PDF, "most": len(PDF)})
    with families.api(families.ana, families.anas) as api:
        api.execute(text("DELETE FROM content.imports"))
        assert api.execute(text("SELECT count(*) FROM content.imports")).scalar_one() == 1
        api.execute(text("DELETE FROM content.documents"))
        assert api.execute(text("SELECT count(*) FROM content.imports")).scalar_one() == 0


def test_the_choice_of_somebody_who_left_stays_without_their_name(families: Families) -> None:
    families.admin("DELETE FROM iam.users WHERE id = :ana", ana=families.ana)
    kept = "SELECT opens FROM content.web_choices WHERE workspace_id = :s AND chosen_by IS NULL"
    assert families.admin(kept, s=families.anas) == ["given"]


@pytest.mark.parametrize("opens", ["searched", "", "GIVEN"])
def test_a_door_has_two_states(families: Families, opens: str) -> None:
    with (
        pytest.raises(DBAPIError, match="violates check constraint"),
        families.api(families.ana, families.anas) as api,
    ):
        api.execute(CHOOSE, {"space": families.anas, "opens": opens})
