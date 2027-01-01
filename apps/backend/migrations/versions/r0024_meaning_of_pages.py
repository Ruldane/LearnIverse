"""The meaning of each page, for one version of its text, see ADR 0035."""

from alembic import op

revision = "0024"
down_revision = "0023"

ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"
# The job of a worker, for who asked and as long as they have access.
ASKED = f"""
    jobs.id = $1 AND jobs.kind = 'read_meaning' AND jobs.workspace_id = {ADULT}
    AND jobs.user_id = (SELECT iam.actor())
"""
WORDS = """
    search.words_of((
        SELECT string_agg(text, ' ' ORDER BY line) FROM search.lines_of({space}, {reading}, {page})
    ))
"""
THIS_PAGE = "workspace_id = NEW.workspace_id AND reading_id = NEW.reading_id AND page = NEW.page"


def upgrade() -> None:
    op.execute("GRANT USAGE ON SCHEMA search TO learniverse_worker")
    _tables()
    _when_a_page_is_read()
    _when_a_line_is_corrected()
    _opening()
    _writing()
    _asking_again()


def _tables() -> None:
    # Without a version, nobody has asked for the meaning of this page. Without a space, nobody has read it.
    op.execute("""
        ALTER TABLE search.pages
            ADD COLUMN version uuid,
            ADD COLUMN space text CHECK (length(space) BETWEEN 1 AND 100)
    """)
    op.execute("""
        CREATE TABLE search.passages (
            workspace_id uuid NOT NULL,
            reading_id uuid NOT NULL,
            page smallint NOT NULL,
            number smallint NOT NULL CHECK (number BETWEEN 0 AND 199),
            first_line smallint NOT NULL CHECK (first_line >= 0),
            last_line smallint NOT NULL CHECK (last_line >= first_line),
            meaning public.vector(256) NOT NULL,
            PRIMARY KEY (workspace_id, reading_id, page, number),
            FOREIGN KEY (workspace_id, reading_id, page) REFERENCES search.pages ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE search.passages ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE search.passages FORCE ROW LEVEL SECURITY")
    for name in (
        "adults_only ON search.passages FOR SELECT TO learniverse_app",
        "writing ON search.passages TO learniverse_owner",
    ):
        op.execute(f"CREATE POLICY {name} USING (workspace_id = {ADULT})")
    op.execute("GRANT SELECT ON search.passages TO learniverse_app")


def _when_a_page_is_read() -> None:
    op.execute(f"""
        CREATE OR REPLACE FUNCTION search.keep_pages() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        DECLARE
            version CONSTANT uuid := uuidv7();
        BEGIN
            INSERT INTO search.pages (workspace_id, reading_id, page, version, words)
            SELECT NEW.workspace_id, NEW.id, page, version,
                   {WORDS.format(space="NEW.workspace_id", reading="NEW.id", page="page")}
            FROM generate_series(0, jsonb_array_length(NEW.pages) - 1) AS page;
            PERFORM ops.ask_job('read_meaning', version);
            RETURN NULL;
        END $$
    """)


def _when_a_line_is_corrected() -> None:
    # The lock comes first, in a statement of its own. The next ones then see what the other adult wrote,
    # and what a worker wrote.
    op.execute(f"""
        CREATE OR REPLACE FUNCTION search.keep_page() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        DECLARE
            new_version CONSTANT uuid := uuidv7();
        BEGIN
            PERFORM FROM search.pages WHERE {THIS_PAGE} FOR UPDATE;
            DELETE FROM search.passages WHERE {THIS_PAGE};
            UPDATE search.pages
            SET version = new_version, space = NULL,
                words = {WORDS.format(space="NEW.workspace_id", reading="NEW.reading_id", page="NEW.page")}
            WHERE {THIS_PAGE};
            PERFORM ops.ask_job('read_meaning', new_version);
            RETURN NULL;
        END $$
    """)


def _opening() -> None:
    # Like the words, nobody has 50,000 letters on a page. The line that crosses this limit is cut.
    op.execute(f"""
        CREATE FUNCTION search.open_pages(job uuid, attempt integer)
        RETURNS TABLE (reading_id uuid, page integer, lines integer[], texts text[])
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT pages.reading_id, pages.page::integer, said.lines, said.texts
            FROM ops.jobs
            JOIN search.pages ON pages.workspace_id = jobs.workspace_id AND pages.version = jobs.target
            CROSS JOIN LATERAL (
                SELECT coalesce(array_agg(line ORDER BY line), '{{}}') AS lines,
                       coalesce(array_agg(left(text, 50000 - before::integer) ORDER BY line), '{{}}') AS texts
                FROM (
                    SELECT line, text, sum(length(text)) OVER (ORDER BY line) - length(text) AS before
                    FROM search.lines_of(pages.workspace_id, pages.reading_id, pages.page)
                ) AS counted
                WHERE before < 50000
            ) AS said
            WHERE {ASKED} AND jobs.state = 'running' AND jobs.attempts = $2
            ORDER BY pages.reading_id, pages.page
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION search.open_pages(uuid, integer) TO learniverse_worker")


def _writing() -> None:
    # In the transaction that completes the job. A page that was corrected since has another version.
    op.execute(f"""
        CREATE FUNCTION search.write_meaning(
            job uuid, reading uuid, page integer, space text, passages jsonb
        ) RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH read AS (
                UPDATE search.pages SET space = $4
                FROM ops.jobs
                WHERE {ASKED} AND jobs.state = 'completed'
                  AND pages.workspace_id = jobs.workspace_id AND pages.version = jobs.target
                  AND pages.reading_id = $2 AND pages.page = $3 AND pages.space IS NULL
                RETURNING pages.workspace_id, pages.reading_id, pages.page
            )
            INSERT INTO search.passages
                (workspace_id, reading_id, page, number, first_line, last_line, meaning)
            SELECT read.workspace_id, read.reading_id, read.page, number - 1,
                   (passage ->> 'first')::smallint, (passage ->> 'last')::smallint,
                   (passage ->> 'vector')::public.vector
            FROM read, jsonb_array_elements($5) WITH ORDINALITY AS said (passage, number)
        $$
    """)
    op.execute("""
        GRANT EXECUTE ON FUNCTION search.write_meaning(uuid, uuid, integer, text, jsonb) TO learniverse_worker
    """)


def _asking_again() -> None:
    """For the pages of a child that have no meaning in this space, when no job will give them one."""
    op.execute(f"""
        CREATE FUNCTION search.ask_meaning(profile uuid, space text) RETURNS void
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        DECLARE
            waiting record;
            new_version uuid;
        BEGIN
            -- One reading after the other, always in this order: two questions never wait for each other.
            FOR waiting IN
                SELECT readings.workspace_id, readings.id FROM content.documents
                JOIN content.readings ON readings.workspace_id = documents.workspace_id
                    AND readings.document_id = documents.id
                WHERE documents.workspace_id = {ADULT} AND documents.profile_id = $1
                ORDER BY readings.id
            LOOP
                new_version := uuidv7();
                PERFORM FROM search.pages
                WHERE pages.workspace_id = waiting.workspace_id AND pages.reading_id = waiting.id
                ORDER BY pages.page FOR UPDATE;
                UPDATE search.pages SET version = new_version, space = NULL
                WHERE pages.workspace_id = waiting.workspace_id AND pages.reading_id = waiting.id
                  AND pages.space IS DISTINCT FROM $2
                  AND NOT EXISTS (
                      SELECT FROM ops.jobs
                      WHERE jobs.workspace_id = pages.workspace_id AND jobs.kind = 'read_meaning'
                        AND jobs.target = pages.version AND jobs.state IN ('queued', 'running')
                  );
                CONTINUE WHEN NOT FOUND;
                DELETE FROM search.passages USING search.pages
                WHERE pages.workspace_id = waiting.workspace_id AND pages.reading_id = waiting.id
                  AND pages.version = new_version AND passages.workspace_id = pages.workspace_id
                  AND passages.reading_id = pages.reading_id AND passages.page = pages.page;
                PERFORM ops.ask_job('read_meaning', new_version);
            END LOOP;
        END $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION search.ask_meaning(uuid, text) TO learniverse_app")
