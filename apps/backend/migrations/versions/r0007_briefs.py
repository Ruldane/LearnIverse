"""What an adult says about how a child learns, see ADR 0013."""

from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    # Closed choices only: a text about a child would need the encryption of risk R2.
    op.execute("""
        CREATE TABLE learn.briefs (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            subject text NOT NULL CHECK (subject ~ '^[a-z][a-z_]{0,39}$'),
            version uuid NOT NULL DEFAULT uuidv7(),
            pace text NOT NULL CHECK (pace IN ('rebuild', 'steady', 'accelerate')),
            first_help text NOT NULL CHECK (first_help IN ('question', 'example', 'picture')),
            minutes smallint NOT NULL CHECK (minutes BETWEEN 5 AND 60),
            PRIMARY KEY (workspace_id, profile_id, subject),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE learn.briefs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.briefs FORCE ROW LEVEL SECURITY")
    # The opposite of the work of a child: a session that belongs to a child sees nothing here.
    op.execute("""
        CREATE POLICY adults_only ON learn.briefs TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL)
    """)
    op.execute("""
        GRANT SELECT, DELETE, INSERT (workspace_id, profile_id, subject, pace, first_help, minutes),
              UPDATE (version, pace, first_help, minutes) ON learn.briefs TO learniverse_app
    """)
