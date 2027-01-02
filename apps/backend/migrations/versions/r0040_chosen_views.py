"""How a child chose to see a lesson, see ADR 0066."""

from alembic import op

revision = "0040"
down_revision = "0039"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE learn.chosen_views (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            letters text NOT NULL CHECK (letters IN ('usual', 'large', 'largest')),
            one_at_a_time boolean NOT NULL,
            PRIMARY KEY (workspace_id, profile_id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE learn.chosen_views ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.chosen_views FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY own ON learn.chosen_views TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile()))
    """)
    op.execute("""
        GRANT SELECT,
            INSERT (workspace_id, profile_id, letters, one_at_a_time),
            UPDATE (letters, one_at_a_time)
        ON learn.chosen_views TO learniverse_app
    """)
