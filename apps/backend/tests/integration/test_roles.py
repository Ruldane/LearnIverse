"""What each database role can do. Every test signs in as the role it judges."""

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError

from tests.integration.conftest import connect, url

ROLES = {
    "learniverse_owner": "learniverse",
    "learniverse_app": "learniverse",
    "learniverse_worker": "learniverse",
    "learniverse_identity": "identity",
}


@pytest.mark.parametrize(("role", "database"), ROLES.items())
def test_no_role_of_the_application_has_a_special_power(role: str, database: str) -> None:
    query = """
        SELECT rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, rolreplication,
               EXISTS (SELECT FROM pg_auth_members WHERE member = pg_roles.oid)
        FROM pg_roles WHERE rolname = current_user
    """
    with connect(role, database).connect() as connection:
        assert not any(connection.execute(text(query)).one())


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("database", ["learniverse", "identity", "postgres", "template1"])
def test_a_role_opens_its_own_database_only(role: str, database: str) -> None:
    engine = connect(role, database)
    if database == ROLES[role]:
        engine.connect().close()
    else:
        with pytest.raises(OperationalError, match="permission denied for database"):
            engine.connect()


@pytest.mark.parametrize("role", ROLES)
def test_a_wrong_password_is_refused(role: str) -> None:
    engine = create_engine(url(role, ROLES[role]).set(password="wrong"))
    with pytest.raises(OperationalError, match="password authentication failed"):
        engine.connect()


@pytest.mark.parametrize(
    "statement",
    [
        "CREATE TABLE public.intruder (id int)",
        "CREATE TEMPORARY TABLE intruder (id int)",
        "CREATE SCHEMA intruder",
        "CREATE EXTENSION pgcrypto",
        "SET ROLE learniverse_owner",
    ],
)
@pytest.mark.parametrize("role", ["learniverse_app", "learniverse_worker"])
def test_who_serves_people_cannot_change_the_structure(role: str, statement: str) -> None:
    with (
        connect(role).connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text(statement))


def test_the_api_role_can_compare_vectors() -> None:
    with connect("learniverse_app").connect() as connection:
        assert connection.execute(text("SELECT '[0,3]'::vector <-> '[4,0]'::vector")).scalar_one() == 5
