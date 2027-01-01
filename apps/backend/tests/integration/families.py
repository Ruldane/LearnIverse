"""Two families in one base, and what each person or child reaches with the role of the API."""

from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from uuid import UUID

from sqlalchemy import Connection, text

from tests.integration.conftest import connect

# What a table looks like when a whole family shares it.
NOTES = """
    CREATE TABLE public.notes (
        workspace_id uuid NOT NULL REFERENCES iam.workspaces ON DELETE CASCADE,
        id uuid NOT NULL DEFAULT uuidv7(),
        body text NOT NULL,
        PRIMARY KEY (workspace_id, id)
    );
    ALTER TABLE public.notes ENABLE ROW LEVEL SECURITY;
    ALTER TABLE public.notes FORCE ROW LEVEL SECURITY;
    CREATE POLICY same_workspace ON public.notes TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()));
    GRANT SELECT, INSERT, UPDATE, DELETE ON public.notes TO learniverse_app;
"""

# What the effect of a job looks like: the worker has no right on a table, only on a function that writes.
NOTE = """
    CREATE FUNCTION public.note(body text) RETURNS void
    LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
        INSERT INTO public.notes (workspace_id, body) VALUES (iam.allowed_workspace(), $1)
    $$
"""

ACT_AS = text("""
    SELECT set_config('app.user_id', :who, true), set_config('app.workspace_id', :where, true),
           set_config('app.profile_id', :child, true)
""")


class Families:
    """Ana and Ben each have a space with one note."""

    def __init__(self, database: str) -> None:
        self.database = database
        with connect("learniverse_owner", database).begin() as owner:
            owner.execute(text(NOTES))
        self.admin(NOTE)
        self.ana, self.ben = self._person("ana"), self._person("ben")
        self.anas, self.bens = self._space(self.ana), self._space(self.ben)

    def api(self, *who: UUID | None) -> AbstractContextManager[Connection]:
        return self._as("learniverse_app", *who)

    def worker(self, *who: UUID | None) -> AbstractContextManager[Connection]:
        return self._as("learniverse_worker", *who)

    @contextmanager
    def _as(
        self, role: str, person: UUID | None = None, space: UUID | None = None, child: UUID | None = None
    ) -> Iterator[Connection]:
        with connect(role, self.database).begin() as connection:
            who = {"who": str(person or ""), "where": str(space or ""), "child": str(child or "")}
            connection.execute(ACT_AS, who)
            yield connection

    def admin(self, statement: str, **values: object) -> list[object]:
        """Outside every protection, to prepare and to look."""
        with connect("postgres", self.database).begin() as connection:
            result = connection.execute(text(statement), values)
            return list(result.scalars()) if result.returns_rows else []

    def _person(self, name: str) -> UUID:
        with self.api() as connection:
            query = text("INSERT INTO iam.users (issuer, subject) VALUES ('test', :name) RETURNING id")
            person: UUID = connection.execute(query, {"name": name}).scalar_one()
            return person

    def _space(self, person: UUID) -> UUID:
        with self.api(person) as connection:
            connection.execute(text("SELECT iam.open_family()"))
            space: UUID = connection.execute(text("SELECT id FROM iam.workspaces")).scalar_one()
        self.admin("INSERT INTO notes (workspace_id, body) VALUES (:space, 'private')", space=space)
        return space
