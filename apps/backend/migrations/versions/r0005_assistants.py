"""The child that an adult opens to assistants, see ADR 0011."""

from alembic import op

revision = "0005"
down_revision = "0004"

MINE = "user_id = (SELECT iam.actor())"
AN_ADULT = f"{MINE} AND (SELECT iam.acting_profile()) IS NULL"
HERE = f"{AN_ADULT} AND workspace_id = (SELECT iam.allowed_workspace())"


def upgrade() -> None:
    # One row for each adult. A second child would need a token that says which child it is for.
    op.execute("""
        CREATE TABLE iam.assistants (
            user_id uuid PRIMARY KEY REFERENCES iam.users ON DELETE CASCADE,
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            opened_at timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX assistants_of_a_profile ON iam.assistants (workspace_id, profile_id)")
    op.execute("ALTER TABLE iam.assistants ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE iam.assistants FORCE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY own ON iam.assistants FOR SELECT TO learniverse_app USING ({MINE})")
    op.execute(f"CREATE POLICY opened ON iam.assistants FOR INSERT TO learniverse_app WITH CHECK ({HERE})")
    op.execute(f"""
        CREATE POLICY moved ON iam.assistants FOR UPDATE TO learniverse_app
        USING ({AN_ADULT}) WITH CHECK ({HERE})
    """)
    op.execute(f"CREATE POLICY closed ON iam.assistants FOR DELETE TO learniverse_app USING ({AN_ADULT})")
    op.execute("""
        GRANT SELECT, DELETE, INSERT (user_id, workspace_id, profile_id),
              UPDATE (workspace_id, profile_id, opened_at) ON iam.assistants TO learniverse_app
    """)
