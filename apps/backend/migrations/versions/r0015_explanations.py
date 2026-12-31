"""What a child says about how they chose, see ADR 0021."""

from alembic import op

revision = "0015"
down_revision = "0014"

MINE = "workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile())"


def upgrade() -> None:
    # The link needs an answer of the same child, and one answer has one explanation.
    op.execute("""
        CREATE TABLE assessment.explanations (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            session_id uuid NOT NULL,
            turn smallint NOT NULL,
            explanation text NOT NULL CHECK (explanation IN ('bigger_number', 'guess', 'slip', 'other')),
            by_assistant boolean NOT NULL,
            said_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, profile_id, session_id, turn),
            FOREIGN KEY (workspace_id, profile_id, session_id, turn)
                REFERENCES assessment.attempts ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE assessment.explanations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE assessment.explanations FORCE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY own ON assessment.explanations TO learniverse_app USING ({MINE})")
    # Never changed, never erased alone.
    op.execute("GRANT SELECT, INSERT ON assessment.explanations TO learniverse_app")
