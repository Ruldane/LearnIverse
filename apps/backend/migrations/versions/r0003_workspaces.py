"""Family spaces and who belongs to them. PostgreSQL refuses the rows of another space, see ADR 0008."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    _tables()
    _who_and_where()
    _rules()
    _door()


def _tables() -> None:
    op.execute("""
        CREATE TABLE iam.workspaces (
            id uuid PRIMARY KEY DEFAULT uuidv7(),
            kind text NOT NULL CHECK (kind IN ('family')),
            opened_by uuid REFERENCES iam.users ON DELETE SET NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    # Makes a second click or a retry harmless.
    op.execute("CREATE UNIQUE INDEX one_family_each ON iam.workspaces (opened_by) WHERE kind = 'family'")
    op.execute("""
        CREATE TABLE iam.memberships (
            workspace_id uuid NOT NULL REFERENCES iam.workspaces ON DELETE CASCADE,
            user_id uuid NOT NULL REFERENCES iam.users ON DELETE CASCADE,
            role text NOT NULL CHECK (role IN ('guardian')),
            joined_at timestamptz NOT NULL DEFAULT now(),
            revoked_at timestamptz,
            PRIMARY KEY (workspace_id, user_id)
        )
    """)
    op.execute("CREATE INDEX memberships_user_id ON iam.memberships (user_id)")


def _who_and_where() -> None:
    # After a first transaction the setting is empty instead of missing. Both mean nobody.
    op.execute("""
        CREATE FUNCTION iam.actor() RETURNS uuid LANGUAGE sql STABLE
        RETURN nullif(current_setting('app.user_id', true), '')::uuid
    """)
    # Repeats the conditions of the policy `own` on purpose: if members can see each other one day,
    # seeing the membership of somebody must not give its rights. Same reason in the policy `member`.
    op.execute("""
        CREATE FUNCTION iam.allowed_workspace() RETURNS uuid LANGUAGE sql STABLE
        RETURN (
            SELECT workspace_id FROM iam.memberships
            WHERE workspace_id = nullif(current_setting('app.workspace_id', true), '')::uuid
              AND user_id = iam.actor() AND revoked_at IS NULL
        )
    """)
    op.execute("GRANT EXECUTE ON FUNCTION iam.actor(), iam.allowed_workspace() TO learniverse_app")


def _rules() -> None:
    for table in ("iam.workspaces", "iam.memberships"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY own ON iam.memberships FOR SELECT TO learniverse_app
        USING (user_id = iam.actor() AND revoked_at IS NULL)
    """)
    op.execute("""
        CREATE POLICY member ON iam.workspaces FOR SELECT TO learniverse_app
        USING (id IN (SELECT workspace_id FROM iam.memberships
                      WHERE user_id = iam.actor() AND revoked_at IS NULL))
    """)
    # Who opened a space stays out of reach of the application.
    op.execute("GRANT SELECT (id, kind) ON iam.workspaces TO learniverse_app")
    op.execute("GRANT SELECT ON iam.memberships TO learniverse_app")


def _door() -> None:
    """The only way for the application to write in these two tables. It takes no argument to lie about."""
    op.execute("""
        CREATE POLICY opening ON iam.workspaces FOR INSERT TO learniverse_owner
        WITH CHECK (opened_by = iam.actor())
    """)
    op.execute("""
        CREATE POLICY opening ON iam.memberships FOR INSERT TO learniverse_owner
        WITH CHECK (user_id = iam.actor())
    """)
    op.execute("""
        CREATE FUNCTION iam.open_family() RETURNS void
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        DECLARE
            opened uuid := uuidv7();
        BEGIN
            INSERT INTO iam.workspaces (id, kind, opened_by) VALUES (opened, 'family', iam.actor())
            ON CONFLICT DO NOTHING;
            IF FOUND THEN
                INSERT INTO iam.memberships (workspace_id, user_id, role)
                VALUES (opened, iam.actor(), 'guardian');
            END IF;
        END $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION iam.open_family() TO learniverse_app")
