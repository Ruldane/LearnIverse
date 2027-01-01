"""The documents of a child, for the adults of the family, see ADR 0027."""

from alembic import op

revision = "0018"
down_revision = "0017"


def upgrade() -> None:
    op.execute("CREATE SCHEMA content")
    op.execute("GRANT USAGE ON SCHEMA content TO learniverse_app")
    # digest: of what is kept. The name that the file had is not here: it often says who the child is.
    op.execute("""
        CREATE TABLE content.documents (
            workspace_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT uuidv7(),
            profile_id uuid NOT NULL,
            digest text NOT NULL CHECK (digest ~ '^[0-9a-f]{64}$'),
            kind text NOT NULL,
            width integer CHECK (width > 0),
            height integer CHECK (height > 0),
            content bytea NOT NULL CHECK (octet_length(content) <= 50000000),
            size integer NOT NULL GENERATED ALWAYS AS (octet_length(content)) STORED,
            added_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, id),
            UNIQUE (workspace_id, profile_id, digest),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE,
            CONSTRAINT real_kind CHECK (CASE kind
                WHEN 'image/jpeg' THEN substring(content FROM 1 FOR 3) = '\\xffd8ff'::bytea
                WHEN 'image/png' THEN substring(content FROM 1 FOR 8) = '\\x89504e470d0a1a0a'::bytea
                WHEN 'application/pdf' THEN substring(content FROM 1 FOR 5) = '%PDF-'::bytea
                ELSE false END)
        )
    """)
    # These files are compressed already.
    op.execute("ALTER TABLE content.documents ALTER content SET STORAGE EXTERNAL")
    op.execute("ALTER TABLE content.documents ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.documents FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY adults_only ON content.documents TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL)
    """)
    op.execute("""
        GRANT SELECT, DELETE, INSERT (workspace_id, profile_id, digest, kind, width, height, content)
            ON content.documents TO learniverse_app
    """)
