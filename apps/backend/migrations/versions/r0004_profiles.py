"""One profile per child, and sessions that belong to one of them, see ADR 0009."""

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.execute("CREATE SCHEMA learn")
    op.execute("GRANT USAGE ON SCHEMA learn TO learniverse_app")
    # Null means an adult. After a first transaction the setting is empty instead of missing.
    op.execute("""
        CREATE FUNCTION iam.acting_profile() RETURNS uuid LANGUAGE sql STABLE
        RETURN nullif(current_setting('app.profile_id', true), '')::uuid
    """)
    op.execute("GRANT EXECUTE ON FUNCTION iam.acting_profile() TO learniverse_app")
    _profiles()
    _sessions()


def _profiles() -> None:
    op.execute("""
        CREATE TABLE learn.profiles (
            workspace_id uuid NOT NULL REFERENCES iam.workspaces ON DELETE CASCADE,
            id uuid NOT NULL DEFAULT uuidv7(),
            alias text NOT NULL CHECK (alias = btrim(alias) AND char_length(alias) BETWEEN 1 AND 30),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, id)
        )
    """)
    # Two children with one nickname cannot be told apart. Also makes a second click harmless.
    op.execute("CREATE UNIQUE INDEX one_alias_each ON learn.profiles (workspace_id, lower(alias))")
    op.execute("ALTER TABLE learn.profiles ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.profiles FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY visible ON learn.profiles FOR SELECT TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace())
               AND id = coalesce((SELECT iam.acting_profile()), id))
    """)
    op.execute("""
        CREATE POLICY added_by_an_adult ON learn.profiles FOR INSERT TO learniverse_app
        WITH CHECK (workspace_id = (SELECT iam.allowed_workspace())
                    AND (SELECT iam.acting_profile()) IS NULL)
    """)
    op.execute("GRANT SELECT, INSERT (workspace_id, alias) ON learn.profiles TO learniverse_app")


def _sessions() -> None:
    """No right to update these columns: a session never moves to another child, or to the adult."""
    op.execute("""
        ALTER TABLE iam.sessions
            ADD workspace_id uuid,
            ADD profile_id uuid,
            ADD CHECK ((workspace_id IS NULL) = (profile_id IS NULL)),
            ADD FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
    """)
    op.execute("""
        CREATE INDEX sessions_of_a_profile ON iam.sessions (workspace_id, profile_id)
        WHERE profile_id IS NOT NULL
    """)
