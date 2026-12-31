"""People who can sign in, and their sessions. No name, no email: only what the sign-in service calls them."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("CREATE SCHEMA iam")
    op.execute("GRANT USAGE ON SCHEMA iam TO learniverse_app")
    op.execute("""
        CREATE TABLE iam.users (
            id uuid PRIMARY KEY DEFAULT uuidv7(),
            issuer text NOT NULL,
            subject text NOT NULL CHECK (subject <> ''),
            status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'disabled')),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (issuer, subject)
        )
    """)
    # The cookie holds the value, this table only its SHA-256: a stolen copy opens no session.
    # id_token names the session to end at the sign-in service. It gives no access by itself.
    op.execute("""
        CREATE TABLE iam.sessions (
            token_hash bytea PRIMARY KEY CHECK (octet_length(token_hash) = 32),
            user_id uuid NOT NULL REFERENCES iam.users ON DELETE CASCADE,
            id_token text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            last_seen_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL
        )
    """)
    op.execute("CREATE INDEX sessions_user_id ON iam.sessions (user_id)")
    op.execute("GRANT SELECT, INSERT ON iam.users TO learniverse_app")
    op.execute("GRANT SELECT, INSERT, DELETE, UPDATE (last_seen_at) ON iam.sessions TO learniverse_app")
