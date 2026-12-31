"""One effect for one request of a child, however often it is sent, see ADR 0017."""

from alembic import op

revision = "0011"
down_revision = "0010"

OWN = """
    workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile())
    AND user_id = (SELECT iam.actor())
"""


def upgrade() -> None:
    # asked: a digest of the request, never its content. result: what the action answered, small by rule.
    # Both are empty for nobody else than the transaction that is still making the change.
    op.execute("""
        CREATE TABLE ops.receipts (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            user_id uuid NOT NULL REFERENCES iam.users ON DELETE CASCADE,
            action text NOT NULL CHECK (action ~ '^[a-z][a-z0-9_]{0,63}$'),
            request_id uuid NOT NULL,
            asked text NOT NULL CHECK (asked ~ '^[0-9a-f]{64}$'),
            result jsonb CHECK (octet_length(result::text) <= 4000),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, profile_id, user_id, action, request_id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX receipts_user_id ON ops.receipts (user_id)")
    op.execute("ALTER TABLE ops.receipts ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ops.receipts FORCE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY own ON ops.receipts TO learniverse_app USING ({OWN})")
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, profile_id, user_id, action, request_id, asked), UPDATE (result),
            DELETE ON ops.receipts TO learniverse_app
    """)
