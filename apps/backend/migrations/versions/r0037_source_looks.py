"""The last look at each official source, see ADR 0061."""

from alembic import op

revision = "0037"
down_revision = "0036"


def upgrade() -> None:
    op.execute("CREATE SCHEMA sources")
    op.execute("GRANT USAGE ON SCHEMA sources TO learniverse_app, learniverse_worker")
    # No person, family or child. The registry is a file: nothing here says which sources exist.
    # Before the first answer, looked_at is empty. After it, an empty digest means that the page is gone.
    op.execute("""
        CREATE TABLE sources.looks (
            source_id text PRIMARY KEY CHECK (source_id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
            next_at timestamptz NOT NULL,
            looked_at timestamptz,
            sha256 text CHECK (sha256 ~ '^[0-9a-f]{64}$'),
            CHECK (looked_at IS NOT NULL OR sha256 IS NULL)
        )
    """)
    op.execute("GRANT SELECT ON sources.looks TO learniverse_app")
    _watching()


def _watching() -> None:
    # The first in the order has waited for the longest time: when it is not due, no other one is.
    # Two workers that ask together: the second one waits for the row, and then finds that it is not due.
    op.execute("""
        CREATE FUNCTION sources.next_look(ids text[]) RETURNS text
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            INSERT INTO sources.looks AS known (source_id, next_at)
            SELECT asked.id, now() + interval '1 day'
            FROM unnest(ids) AS asked (id) LEFT JOIN sources.looks ON looks.source_id = asked.id
            ORDER BY looks.next_at NULLS FIRST, asked.id LIMIT 1
            ON CONFLICT (source_id) DO UPDATE SET next_at = excluded.next_at WHERE known.next_at <= now()
            RETURNING source_id
        $$
    """)
    op.execute("""
        CREATE FUNCTION sources.keep_look(id text, sha256 text) RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            UPDATE sources.looks SET next_at = now() + interval '7 days', looked_at = now(), sha256 = $2
            WHERE source_id = $1
        $$
    """)
    op.execute("""
        GRANT EXECUTE ON FUNCTION sources.next_look(text[]), sources.keep_look(text, text)
        TO learniverse_worker
    """)
