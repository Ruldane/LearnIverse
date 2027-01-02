"""Where a child chose to work, see ADR 0064."""

from alembic import op

revision = "0039"
down_revision = "0038"


def upgrade() -> None:
    # The list of places is in the application: a name that it no longer knows counts as no choice.
    op.execute("""
        CREATE TABLE learn.chosen_worlds (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            world text NOT NULL CHECK (world ~ '^[a-z][a-z_]{0,39}$'),
            PRIMARY KEY (workspace_id, profile_id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE learn.chosen_worlds ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.chosen_worlds FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY own ON learn.chosen_worlds TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile()))
    """)
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, profile_id, world), UPDATE (world)
        ON learn.chosen_worlds TO learniverse_app
    """)
