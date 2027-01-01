"""Two families in one base, attacked with the role of the API. PostgreSQL has to refuse alone."""

import asyncio
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from tests.integration.conftest import connect, url
from tests.integration.families import ACT_AS, Families
from tests.integration.row_security import unprotected

# The table of the tests belongs to a whole family on purpose, not to one child.
SHARED = ["public.notes"]


@pytest.fixture
def families(migrated: str) -> Families:
    return Families(migrated)


def seen(connection: Connection) -> list[UUID]:
    return list(connection.execute(text("SELECT workspace_id FROM notes")).scalars())


def test_a_query_that_forgot_its_condition_shows_one_family_only(families: Families) -> None:
    with families.api(families.ana, families.anas) as connection:
        assert seen(connection) == [families.anas]
        assert connection.execute(text("SELECT id FROM iam.workspaces")).scalars().all() == [families.anas]
        who = text("SELECT workspace_id, user_id FROM iam.memberships")
        assert connection.execute(who).all() == [(families.anas, families.ana)]


def test_nothing_is_visible_without_a_person_a_space_or_a_right(families: Families) -> None:
    for person, space in [
        (None, None),
        (None, families.anas),
        (families.ana, None),
        (families.ana, families.bens),
        (uuid4(), families.anas),
    ]:
        with families.api(person, space) as connection:
            assert seen(connection) == []


def test_the_rows_of_another_family_cannot_be_changed(families: Families) -> None:
    for space in (families.anas, families.bens):
        with families.api(families.ana, space) as connection:
            for attack in ("UPDATE notes SET body = 'x'", "DELETE FROM notes"):
                mine = 1 if space == families.anas else 0
                with connection.begin_nested() as undo:
                    assert connection.execute(text(attack)).rowcount == mine
                    undo.rollback()


@pytest.mark.parametrize(
    "attack",
    [
        "INSERT INTO notes (workspace_id, body) VALUES (:bens, 'x')",
        "UPDATE notes SET workspace_id = :bens",
    ],
)
def test_nothing_can_be_put_into_another_family(families: Families, attack: str) -> None:
    for space in (families.anas, families.bens):
        with families.api(families.ana, space) as connection:
            try:
                changed = connection.execute(text(attack), {"bens": families.bens}).rowcount
            except DBAPIError as error:
                assert "row-level security" in str(error)
            else:
                assert (changed, space) == (0, families.bens)
    assert families.admin("SELECT count(*) FROM notes WHERE workspace_id = :bens", bens=families.bens) == [1]


@pytest.mark.parametrize(
    "attack",
    [
        "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:bens, :ana, 'guardian')",
        "UPDATE iam.memberships SET workspace_id = :bens",
        "UPDATE iam.memberships SET revoked_at = NULL",
        "DELETE FROM iam.memberships",
        "INSERT INTO iam.workspaces (kind, opened_by) VALUES ('family', :ana)",
        "UPDATE iam.workspaces SET opened_by = :ana",
        "SELECT opened_by FROM iam.workspaces",
        "ALTER TABLE notes DISABLE ROW LEVEL SECURITY",
        "DROP POLICY same_workspace ON notes",
        "CREATE OR REPLACE FUNCTION iam.allowed_workspace() RETURNS uuid LANGUAGE sql RETURN uuidv7()",
        "SET ROLE learniverse_owner",
    ],
)
def test_the_api_can_neither_join_a_space_nor_switch_the_wall_off(families: Families, attack: str) -> None:
    with (
        families.api(families.ana, families.anas) as connection,
        pytest.raises(DBAPIError, match=r"permission denied|must be owner"),
    ):
        connection.execute(text(attack), {"ana": families.ana, "bens": families.bens})


def test_asking_postgresql_to_ignore_the_rules_is_an_error(families: Families) -> None:
    with families.api(families.ana, families.anas) as connection:
        connection.execute(text("SET LOCAL row_security = off"))
        with pytest.raises(DBAPIError, match="row-level security"):
            seen(connection)


def test_a_space_cannot_be_opened_for_nobody(families: Families) -> None:
    with families.api() as connection, pytest.raises(DBAPIError, match="row-level security"):
        connection.execute(text("SELECT iam.open_family()"))


@pytest.mark.parametrize(
    "attack",
    [
        "INSERT INTO iam.workspaces (kind, opened_by) VALUES ('family', :ben)",
        "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:anas, :ben, 'guardian')",
    ],
)
def test_the_door_itself_cannot_act_for_somebody_else(families: Families, attack: str) -> None:
    """It runs with the rights of the owner, and these rights stop at the person who acts."""
    with connect("learniverse_owner", families.database).begin() as owner:
        owner.execute(ACT_AS, {"who": str(families.ana), "where": "", "child": ""})
        with pytest.raises(DBAPIError, match="row-level security"):
            owner.execute(text(attack), {"anas": families.anas, "ben": families.ben})


def test_a_person_removed_from_a_space_loses_it_and_cannot_come_back_alone(families: Families) -> None:
    families.admin("UPDATE iam.memberships SET revoked_at = now() WHERE user_id = :ana", ana=families.ana)
    with families.api(families.ana, families.anas) as connection:
        connection.execute(text("SELECT iam.open_family()"))
        assert seen(connection) == []
        for table in ("iam.workspaces", "iam.memberships"):
            assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0


def test_the_space_of_somebody_who_leaves_stays_with_the_others(families: Families) -> None:
    join = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:anas, :ben, 'guardian')"
    families.admin(join, anas=families.anas, ben=families.ben)
    families.admin("DELETE FROM iam.users WHERE id = :ana", ana=families.ana)
    with families.api(families.ben, families.anas) as connection:
        assert seen(connection) == [families.anas]
    with families.api(families.ben, families.bens) as connection:
        assert seen(connection) == [families.bens], "two spaces of one person must not mix"


def test_the_owner_of_the_tables_sees_no_more(families: Families) -> None:
    with connect("learniverse_owner", families.database).connect() as owner:
        for table in ("notes", "iam.workspaces", "iam.memberships"):
            assert owner.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0


def test_seeing_a_membership_does_not_give_its_rights(families: Families) -> None:
    """One day the members of a space will see each other. The wall must not fall with that change."""
    families.admin("CREATE POLICY everybody ON iam.memberships FOR SELECT USING (true)")
    with families.api(families.ana, families.bens) as connection:
        assert connection.execute(text("SELECT count(*) FROM iam.memberships")).scalar_one() == 2
        assert connection.execute(text("SELECT id FROM iam.workspaces")).scalars().all() == [families.anas]
        assert seen(connection) == []
    families.admin("UPDATE iam.memberships SET revoked_at = now()")
    with families.api(families.ana, families.anas) as connection:
        assert connection.execute(text("SELECT id FROM iam.workspaces")).scalars().all() == []
        assert seen(connection) == []


def test_a_connection_keeps_nothing_for_the_next_request(families: Families) -> None:
    """The real pool. Requests that follow each other get the same connection."""

    left_behind = "current_setting('app.user_id', true) || current_setting('app.workspace_id', true)"
    query = text(f"SELECT pg_backend_pid(), array(SELECT workspace_id FROM notes), {left_behind}")

    async def requests() -> list[tuple[int, list[UUID], str]]:
        engine = async_engine(url("learniverse_app", families.database))
        begin = Transactions(engine)
        answers = []
        ana, ben = Actor(families.ana, families.anas), Actor(families.ben, families.bens)
        for actor in (ana, None, ben):
            async with begin(actor) as connection:
                answers.append((await connection.execute(query)).one())
        with pytest.raises(ZeroDivisionError):
            async with begin(ana):
                raise ZeroDivisionError
        async with begin() as connection:
            answers.append((await connection.execute(query)).one())
        await engine.dispose()
        return [(pid, spaces, settings) for pid, spaces, settings in answers]

    answers = asyncio.run(requests())
    assert len({pid for pid, _, _ in answers}) == 1, "the test must reuse one connection"
    assert [spaces for _, spaces, _ in answers] == [[families.anas], [], [families.bens], []]
    assert [answers[1][2], answers[3][2]] == ["", ""], "the name of a person stayed on the connection"


def test_every_table_is_protected(migrated: str) -> None:
    with connect("postgres", migrated).connect() as connection:
        assert unprotected(connection) == []


@pytest.mark.parametrize(
    "mistake",
    [
        "ALTER TABLE notes DISABLE ROW LEVEL SECURITY",
        "ALTER TABLE notes NO FORCE ROW LEVEL SECURITY",
        "DROP POLICY same_workspace ON notes",
        "CREATE POLICY everybody ON notes USING (true)",
        "CREATE POLICY drop_box ON notes FOR INSERT WITH CHECK (true)",
        "ALTER TABLE notes DROP CONSTRAINT notes_pkey, ADD PRIMARY KEY (id)",
    ],
)
def test_a_table_that_forgets_a_rule_is_noticed(families: Families, mistake: str) -> None:
    with connect("postgres", families.database).connect() as connection:
        assert unprotected(connection, SHARED) == []
        connection.execute(text(mistake))
        assert unprotected(connection, SHARED) == ["public.notes"]


def test_a_view_is_noticed_because_it_reads_with_the_rights_of_its_owner(families: Families) -> None:
    with connect("postgres", families.database).connect() as connection:
        connection.execute(text("CREATE VIEW all_notes AS SELECT * FROM notes"))
        assert unprotected(connection, SHARED) == ["public.all_notes"]


def test_a_function_that_lends_the_rights_of_its_owner_fixes_where_names_are_searched(migrated: str) -> None:
    query = text(
        "SELECT proname, proconfig FROM pg_proc WHERE prosecdef AND pronamespace = 'iam'::regnamespace"
        " ORDER BY proname"
    )
    with connect("postgres", migrated).connect() as connection:
        assert connection.execute(query).all() == [
            ("is_owner", ['search_path=""']),
            ("open_family", ['search_path=""']),
        ]
