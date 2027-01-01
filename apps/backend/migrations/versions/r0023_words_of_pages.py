"""The words of each page that was read, to find it again, see ADR 0033."""

from alembic import op

revision = "0023"
down_revision = "0022"

ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"
# What one page says, as the family has it today.
WORDS = """
    search.words_of((
        SELECT string_agg(text, ' ' ORDER BY line) FROM search.lines_of({space}, {reading}, {page})
    ))
"""
TABLES = ("content.readings", "content.corrections", "search.pages")


def upgrade() -> None:
    op.execute("CREATE SCHEMA search")
    op.execute("GRANT USAGE ON SCHEMA search TO learniverse_app")
    _table()
    _words()
    _lines()
    _when_a_page_is_read()
    _when_a_line_is_corrected()
    _what_is_there()


def _table() -> None:
    op.execute("""
        CREATE TABLE search.pages (
            workspace_id uuid NOT NULL,
            reading_id uuid NOT NULL,
            page smallint NOT NULL CHECK (page BETWEEN 0 AND 149),
            words tsvector NOT NULL,
            PRIMARY KEY (workspace_id, reading_id, page),
            FOREIGN KEY (workspace_id, reading_id) REFERENCES content.readings ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE search.pages ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE search.pages FORCE ROW LEVEL SECURITY")
    # The owner acts in the two triggers, for the adult whose transaction it is.
    for name in (
        "adults_only ON search.pages FOR SELECT TO learniverse_app",
        "writing ON search.pages TO learniverse_owner",
        "finding ON content.corrections FOR SELECT TO learniverse_owner",
    ):
        op.execute(f"CREATE POLICY {name} USING (workspace_id = {ADULT})")
    op.execute("GRANT SELECT ON search.pages TO learniverse_app")


def _words() -> None:
    # Without capitals, accents or signs. What stood together stays together: 1/6 gives "1 6".
    op.execute(r"""
        CREATE FUNCTION search.plain(said text) RETURNS text
        LANGUAGE sql IMMUTABLE PARALLEL SAFE SET search_path = '' AS $$
            SELECT btrim(regexp_replace(
                regexp_replace(
                    replace(replace(normalize(lower($1), NFKD), 'œ', 'oe'), 'æ', 'ae'),
                    '[\u0300-\u036f]', '', 'g'
                ), '[^[:alnum:]]+', ' ', 'g'
            ))
        $$
    """)
    # Nobody says in which language a page is: each dictionary adds its own words.
    # Nobody has 50,000 letters on a page. A file can pretend to.
    op.execute("""
        CREATE FUNCTION search.words_of(said text) RETURNS tsvector
        LANGUAGE sql IMMUTABLE PARALLEL SAFE SET search_path = '' AS $$
            SELECT to_tsvector('pg_catalog.french', plain) || to_tsvector('pg_catalog.english', plain)
                || to_tsvector('pg_catalog.simple', plain)
            FROM (SELECT left(search.plain(coalesce($1, '')), 50000)) AS said (plain)
        $$
    """)
    # Each piece between two spaces is searched as it stands. NULL when there is no letter and no number.
    op.execute(r"""
        CREATE FUNCTION search.asked(words text, every boolean) RETURNS tsquery
        LANGUAGE sql IMMUTABLE PARALLEL SAFE SET search_path = '' AS $$
            SELECT websearch_to_tsquery('pg_catalog.french', question)
                || websearch_to_tsquery('pg_catalog.english', question)
                || websearch_to_tsquery('pg_catalog.simple', question)
            FROM (
                SELECT string_agg('"' || plain || '"', CASE WHEN $2 THEN ' ' ELSE ' or ' END)
                FROM regexp_split_to_table($1, '\s+') AS piece, search.plain(piece) AS plain
                WHERE plain <> ''
            ) AS asked (question)
        $$
    """)
    for function in ("plain(text)", "words_of(text)", "asked(text, boolean)"):
        op.execute(f"GRANT EXECUTE ON FUNCTION search.{function} TO learniverse_app")


def _lines() -> None:
    # Not a privileged function: the policies of both tables apply to whoever asks.
    op.execute("""
        CREATE FUNCTION search.lines_of(space uuid, reading uuid, page integer)
        RETURNS TABLE (line integer, text text)
        LANGUAGE sql STABLE SET search_path = '' AS $$
            SELECT (read.number - 1)::integer, coalesce(fixed.text, read.line ->> 'text')
            FROM content.readings
            CROSS JOIN LATERAL
                jsonb_array_elements(readings.pages -> $3) WITH ORDINALITY AS read (line, number)
            LEFT JOIN content.corrections AS fixed
                ON fixed.workspace_id = readings.workspace_id AND fixed.reading_id = readings.id
                AND fixed.page = $3 AND fixed.line = read.number - 1
            WHERE readings.workspace_id = $1 AND readings.id = $2
              AND (fixed.version IS NULL OR fixed.text IS NOT NULL)
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION search.lines_of(uuid, uuid, integer) TO learniverse_app")


def _when_a_page_is_read() -> None:
    op.execute(f"""
        CREATE FUNCTION search.keep_pages() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        BEGIN
            INSERT INTO search.pages (workspace_id, reading_id, page, words)
            SELECT NEW.workspace_id, NEW.id, page,
                   {WORDS.format(space="NEW.workspace_id", reading="NEW.id", page="page")}
            FROM generate_series(0, jsonb_array_length(NEW.pages) - 1) AS page;
            RETURN NULL;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER keep_words AFTER UPDATE OF pages ON content.readings FOR EACH ROW
        WHEN (OLD.pages IS NULL AND NEW.pages IS NOT NULL) EXECUTE FUNCTION search.keep_pages()
    """)


def _when_a_line_is_corrected() -> None:
    # The lock comes first, in a statement of its own. The next one then sees what the other adult wrote.
    op.execute(f"""
        CREATE FUNCTION search.keep_page() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        BEGIN
            PERFORM FROM search.pages
            WHERE workspace_id = NEW.workspace_id AND reading_id = NEW.reading_id AND page = NEW.page
            FOR UPDATE;
            UPDATE search.pages
            SET words = {WORDS.format(space="NEW.workspace_id", reading="NEW.reading_id", page="NEW.page")}
            WHERE workspace_id = NEW.workspace_id AND reading_id = NEW.reading_id AND page = NEW.page;
            RETURN NULL;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER keep_words AFTER INSERT OR UPDATE OF text ON content.corrections
        FOR EACH ROW EXECUTE FUNCTION search.keep_page()
    """)


def _what_is_there() -> None:
    """For every family. Nobody is acting here, so the owner opens its own tables until the end."""
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
    op.execute(f"""
        INSERT INTO search.pages (workspace_id, reading_id, page, words)
        SELECT workspace_id, id, page, {WORDS.format(space="workspace_id", reading="id", page="page")}
        FROM content.readings, generate_series(0, jsonb_array_length(pages) - 1) AS page
    """)
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
