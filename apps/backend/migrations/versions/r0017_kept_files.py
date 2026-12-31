"""A file that was made is kept for a day, see ADR 0026."""

from alembic import op

revision = "0017"
down_revision = "0016"

READABLE = """
    (SELECT iam.actor()) IS NOT NULL AND (NOT adults_only OR (SELECT iam.acting_profile()) IS NULL)
"""


def upgrade() -> None:
    op.execute("CREATE SCHEMA exports")
    op.execute("GRANT USAGE ON SCHEMA exports TO learniverse_app")
    # digest: of the whole document and its options, so a corrected document is another file.
    # No person, family or child: a file about one of them does not belong here.
    op.execute("""
        CREATE TABLE exports.files (
            digest text PRIMARY KEY CHECK (digest ~ '^[0-9a-f]{64}$'),
            adults_only boolean NOT NULL,
            content bytea NOT NULL CHECK (
                substring(content FROM 1 FOR 5) = '%PDF-'::bytea AND octet_length(content) <= 5000000
            ),
            made_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("ALTER TABLE exports.files ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE exports.files FORCE ROW LEVEL SECURITY")
    op.execute(f"""
        CREATE POLICY readable ON exports.files FOR SELECT TO learniverse_app USING ({READABLE})
    """)
    op.execute(f"""
        CREATE POLICY kept ON exports.files FOR INSERT TO learniverse_app WITH CHECK ({READABLE})
    """)
    op.execute("""
        CREATE POLICY too_old ON exports.files FOR DELETE TO learniverse_app
        USING (made_at <= now() - interval '1 day')
    """)
    op.execute("""
        GRANT SELECT, INSERT (digest, adults_only, content), DELETE ON exports.files TO learniverse_app
    """)
