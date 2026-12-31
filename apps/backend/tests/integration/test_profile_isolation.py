"""Two children of one family, attacked with the role of the API. PostgreSQL has to refuse alone."""

import asyncio
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.identity.adapters.repository import PostgresSessions
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.row_security import unprotected

SHARED = ["public.notes"]

# What every later table that holds the work of a child looks like, see docs/data/database.md.
DRAFTS = """
    CREATE TABLE public.drafts (
        workspace_id uuid NOT NULL,
        id uuid NOT NULL DEFAULT uuidv7(),
        profile_id uuid NOT NULL,
        body text NOT NULL,
        PRIMARY KEY (workspace_id, id),
        FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
    );
    ALTER TABLE public.drafts ENABLE ROW LEVEL SECURITY;
    ALTER TABLE public.drafts FORCE ROW LEVEL SECURITY;
    CREATE POLICY own_profile ON public.drafts TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace())
               AND profile_id = (SELECT iam.acting_profile()));
    GRANT SELECT, INSERT, UPDATE, DELETE ON public.drafts TO learniverse_app;
"""


class Children(Families):
    """Leo and Mia live with Ana, Zoe with Ben. Each one wrote a draft."""

    def __init__(self, database: str) -> None:
        super().__init__(database)
        with connect("learniverse_owner", database).begin() as owner:
            owner.execute(text(DRAFTS))
        self.leo = self._child(self.ana, self.anas, "Leo")
        self.mia = self._child(self.ana, self.anas, "Mia")
        self.zoe = self._child(self.ben, self.bens, "Zoe")

    def _child(self, adult: UUID, space: UUID, alias: str) -> UUID:
        add = text("INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id")
        with self.api(adult, space) as connection:
            child: UUID = connection.execute(add, {"space": space, "alias": alias}).scalar_one()
        with self.api(adult, space, child) as connection:
            write = text(
                "INSERT INTO drafts (workspace_id, profile_id, body) VALUES (:space, :child, 'mine')"
            )
            connection.execute(write, {"space": space, "child": child})
        return child


@pytest.fixture
def children(migrated: str) -> Children:
    return Children(migrated)


def seen(connection: Connection) -> list[UUID]:
    return list(connection.execute(text("SELECT profile_id FROM drafts")).scalars())


def names(connection: Connection) -> list[str]:
    return list(connection.execute(text("SELECT alias FROM learn.profiles ORDER BY alias")).scalars())


def test_a_query_that_forgot_its_condition_shows_the_work_of_one_child_only(children: Children) -> None:
    for child, name in ((children.leo, "Leo"), (children.mia, "Mia")):
        with children.api(children.ana, children.anas, child) as connection:
            assert seen(connection) == [child]
            assert names(connection) == [name]


def test_an_adult_sees_the_profiles_of_the_family_but_no_work(children: Children) -> None:
    with children.api(children.ana, children.anas) as connection:
        assert names(connection) == ["Leo", "Mia"]
        assert seen(connection) == []


def test_nothing_is_visible_without_a_person_a_space_or_a_right(children: Children) -> None:
    for person, space, child in [
        (None, None, None),
        (None, children.anas, children.leo),
        (children.ana, None, children.leo),
        (children.ana, children.anas, children.zoe),
        (children.ana, children.bens, children.zoe),
        (children.ana, children.bens, None),
        (children.ana, children.anas, uuid4()),
    ]:
        with children.api(person, space, child) as connection:
            assert seen(connection) == []
            assert names(connection) == []


@pytest.mark.parametrize("attack", ["UPDATE drafts SET body = 'x'", "DELETE FROM drafts"])
def test_the_work_of_a_sibling_cannot_be_changed(children: Children, attack: str) -> None:
    with children.api(children.ana, children.anas, children.leo) as connection:
        assert (
            connection.execute(text(f"{attack} WHERE profile_id = :mia"), {"mia": children.mia}).rowcount == 0
        )
        assert connection.execute(text(attack)).rowcount == 1
    assert children.admin("SELECT body FROM drafts WHERE profile_id = :mia", mia=children.mia) == ["mine"]


@pytest.mark.parametrize(
    "attack",
    [
        "INSERT INTO drafts (workspace_id, profile_id, body) VALUES (:anas, :mia, 'x')",
        "UPDATE drafts SET profile_id = :mia",
        "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:anas, 'Intruder')",
    ],
)
def test_a_child_puts_nothing_elsewhere_and_adds_nobody(children: Children, attack: str) -> None:
    with (
        children.api(children.ana, children.anas, children.leo) as connection,
        pytest.raises(DBAPIError, match="row-level security"),
    ):
        connection.execute(text(attack), {"anas": children.anas, "mia": children.mia})


def test_an_adult_adds_no_profile_to_another_family(children: Children) -> None:
    for space in (children.anas, children.bens):
        with (
            children.api(children.ana, space) as connection,
            pytest.raises(DBAPIError, match="row-level security"),
        ):
            add = text("INSERT INTO learn.profiles (workspace_id, alias) VALUES (:bens, 'Intruder')")
            connection.execute(add, {"bens": children.bens})


@pytest.mark.parametrize(
    "attack",
    [
        "UPDATE learn.profiles SET alias = 'x'",
        "DELETE FROM learn.profiles",
        "DROP POLICY own_profile ON drafts",
        "CREATE OR REPLACE FUNCTION iam.acting_profile() RETURNS uuid LANGUAGE sql RETURN uuidv7()",
        "UPDATE iam.sessions SET profile_id = NULL",
        "UPDATE iam.sessions SET profile_id = uuidv7()",
    ],
)
def test_the_api_can_neither_change_a_profile_nor_the_child_of_a_session(
    children: Children, attack: str
) -> None:
    with (
        children.api(children.ana, children.anas) as connection,
        pytest.raises(DBAPIError, match=r"permission denied|must be owner"),
    ):
        connection.execute(text(attack))


@pytest.mark.parametrize("alias", ["", " ", " Leo", "Leo ", "x" * 31])
def test_a_nickname_that_says_nothing_or_too_much_is_refused(children: Children, alias: str) -> None:
    with (
        children.api(children.ana, children.anas) as connection,
        pytest.raises(DBAPIError, match="check constraint"),
    ):
        add = text("INSERT INTO learn.profiles (workspace_id, alias) VALUES (:anas, :alias)")
        connection.execute(add, {"anas": children.anas, "alias": alias})


def test_work_cannot_be_linked_to_a_child_of_another_family(children: Children) -> None:
    """The administrator bypasses the policies, so the key alone has to refuse."""
    with pytest.raises(DBAPIError, match="foreign key"):
        children.admin(
            "UPDATE drafts SET profile_id = :zoe WHERE profile_id = :leo", zoe=children.zoe, leo=children.leo
        )


@pytest.mark.parametrize(
    ("change", "enters"),
    [
        ("last_seen_at = now()", True),
        ("workspace_id = :anas, profile_id = :leo", False),
        ("last_seen_at = now() - interval '2 hours'", False),
        ("expires_at = now()", False),
    ],
)
def test_only_the_living_session_of_an_adult_becomes_the_one_of_a_child(
    children: Children, change: str, enters: bool
) -> None:
    """Without the checks that come before it in the API."""
    adult, new = b"a" * 32, b"n" * 32
    children.admin(
        """INSERT INTO iam.sessions (token_hash, user_id, id_token, expires_at)
           VALUES (:adult, :ana, 'none', now() + interval '1 hour')""",
        adult=adult,
        ana=children.ana,
    )
    children.admin(f"UPDATE iam.sessions SET {change}", anas=children.anas, leo=children.leo)

    async def enter() -> bool:
        engine = async_engine(url("learniverse_app", children.database))
        entered = await PostgresSessions(Transactions(engine)).enter(adult, new, children.anas, children.mia)
        await engine.dispose()
        return entered

    assert asyncio.run(enter()) is enters
    assert children.admin("SELECT token_hash FROM iam.sessions") == [new if enters else adult]


@pytest.mark.parametrize("half", ["workspace_id = :anas", "profile_id = :leo"])
def test_a_session_names_a_child_and_a_space_or_neither(children: Children, half: str) -> None:
    """Half of a key is never compared with the profiles, so any value would pass."""
    children.admin(
        """INSERT INTO iam.sessions (token_hash, user_id, id_token, expires_at)
           VALUES (:adult, :ana, 'none', now())""",
        adult=b"a" * 32,
        ana=children.ana,
    )
    with pytest.raises(DBAPIError, match="check constraint"):
        children.admin(
            f"UPDATE iam.sessions SET {half} WHERE :anas IS DISTINCT FROM :leo",
            anas=children.anas,
            leo=children.leo,
        )


def test_a_child_loses_everything_when_the_adult_is_removed_from_the_space(children: Children) -> None:
    children.admin("UPDATE iam.memberships SET revoked_at = now() WHERE user_id = :ana", ana=children.ana)
    with children.api(children.ana, children.anas, children.leo) as connection:
        assert (seen(connection), names(connection)) == ([], [])


def test_a_connection_keeps_no_child_for_the_next_request(children: Children) -> None:
    """The real pool. Requests that follow each other get the same connection."""
    query = text("""
        SELECT pg_backend_pid(), array(SELECT profile_id FROM drafts), current_setting('app.profile_id', true)
    """)
    adult = Actor(children.ana, children.anas)
    turns = [
        Actor(children.ana, children.anas, children.leo),
        adult,
        Actor(children.ana, children.anas, children.mia),
        None,
    ]

    async def requests() -> list[tuple[int, list[UUID], str]]:
        engine = async_engine(url("learniverse_app", children.database))
        begin = Transactions(engine)
        answers = []
        for actor in turns:
            async with begin(actor) as connection:
                answers.append((await connection.execute(query)).one())
        await engine.dispose()
        return [(pid, profiles, setting) for pid, profiles, setting in answers]

    answers = asyncio.run(requests())
    assert len({pid for pid, _, _ in answers}) == 1, "the test must reuse one connection"
    assert [profiles for _, profiles, _ in answers] == [[children.leo], [], [children.mia], []]
    assert [answers[1][2], answers[3][2]] == ["", ""], "a child stayed on the connection"


@pytest.mark.parametrize(
    "mistake",
    [
        "DROP POLICY own_profile ON drafts",
        "CREATE POLICY family ON drafts USING (workspace_id = (SELECT iam.allowed_workspace()))",
        "CREATE POLICY child ON drafts USING (profile_id = (SELECT iam.acting_profile()))",
        """CREATE POLICY gift ON drafts FOR INSERT
           WITH CHECK (workspace_id = (SELECT iam.allowed_workspace()))""",
    ],
)
def test_a_table_that_forgets_the_child_is_noticed(children: Children, mistake: str) -> None:
    with connect("postgres", children.database).connect() as connection:
        assert unprotected(connection, SHARED) == []
        connection.execute(text(mistake))
        assert unprotected(connection, SHARED) == ["public.drafts"]


def test_a_table_shared_by_a_family_must_be_declared(children: Children) -> None:
    with connect("postgres", children.database).connect() as connection:
        assert unprotected(connection) == ["public.notes"]
