"""Which school program a child follows, see ADR 0032."""

from alembic import op

revision = "0022"
down_revision = "0021"


def upgrade() -> None:
    # A code and never a sentence: the name of a school would say where a child is.
    op.execute("""
        CREATE TABLE learn.followed_programs (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            subject text NOT NULL CHECK (subject ~ '^[a-z][a-z_]{0,39}$'),
            version uuid NOT NULL DEFAULT uuidv7(),
            follows text NOT NULL CHECK (follows ~ '^[a-z][a-z0-9_-]{0,39}$'),
            said_on date NOT NULL DEFAULT (now() AT TIME ZONE 'UTC')::date,
            PRIMARY KEY (workspace_id, profile_id, subject),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE learn.followed_programs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.followed_programs FORCE ROW LEVEL SECURITY")
    # Like a brief: a session that belongs to a child, or an application, sees nothing here.
    op.execute("""
        CREATE POLICY adults_only ON learn.followed_programs TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL)
    """)
    op.execute("""
        GRANT SELECT, DELETE, INSERT (workspace_id, profile_id, subject, follows),
              UPDATE (version, follows, said_on) ON learn.followed_programs TO learniverse_app
    """)
