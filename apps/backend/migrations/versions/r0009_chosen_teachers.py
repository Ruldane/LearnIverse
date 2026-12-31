"""Who a child chose to help them, see ADR 0015."""

from alembic import op

revision = "0009"
down_revision = "0008"


def upgrade() -> None:
    # The list of teachers is in the application: a name that it no longer knows counts as no choice.
    op.execute("""
        CREATE TABLE learn.chosen_teachers (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            teacher text NOT NULL CHECK (teacher ~ '^[a-z][a-z_]{0,39}$'),
            PRIMARY KEY (workspace_id, profile_id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE learn.chosen_teachers ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.chosen_teachers FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY own ON learn.chosen_teachers TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile()))
    """)
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, profile_id, teacher), UPDATE (teacher)
        ON learn.chosen_teachers TO learniverse_app
    """)
