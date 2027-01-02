"""What looked wrong to a child in a lesson, for the adults of the family, see ADR 0067."""

from alembic import op

revision = "0041"
down_revision = "0040"


def upgrade() -> None:
    # The two numbers of the question stay with it: a later release can ask the same turn another way.
    op.execute("""
        CREATE TABLE tutor.troubles (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            session_id uuid NOT NULL,
            turn smallint NOT NULL CHECK (turn BETWEEN 1 AND 20),
            what text NOT NULL CHECK (what IN ('words', 'drawing', 'judged', 'other')),
            first_parts smallint NOT NULL,
            second_parts smallint NOT NULL,
            PRIMARY KEY (workspace_id, profile_id, session_id, turn, what),
            FOREIGN KEY (workspace_id, profile_id, session_id) REFERENCES tutor.sessions ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE tutor.troubles ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE tutor.troubles FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY own ON tutor.troubles TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile()))
    """)
    op.execute("""
        CREATE POLICY read_by_an_adult ON tutor.troubles FOR SELECT TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL)
    """)
    # Never changed, never erased alone.
    op.execute("GRANT SELECT, INSERT ON tutor.troubles TO learniverse_app")
