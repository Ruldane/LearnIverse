"""A picture of each page that a browser cannot show by itself, see ADR 0029."""

from alembic import op

revision = "0021"
down_revision = "0020"

ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE content.reading_pictures (
            workspace_id uuid NOT NULL,
            reading_id uuid NOT NULL,
            page integer NOT NULL CHECK (page BETWEEN 0 AND 149),
            content bytea NOT NULL CHECK (
                octet_length(content) <= 5000000 AND substring(content FROM 1 FOR 3) = '\\xffd8ff'::bytea
            ),
            PRIMARY KEY (workspace_id, reading_id, page),
            FOREIGN KEY (workspace_id, reading_id) REFERENCES content.readings ON DELETE CASCADE
        )
    """)
    # A JPEG is compressed already.
    op.execute("ALTER TABLE content.reading_pictures ALTER content SET STORAGE EXTERNAL")
    op.execute("ALTER TABLE content.reading_pictures ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.reading_pictures FORCE ROW LEVEL SECURITY")
    op.execute(f"""
        CREATE POLICY adults_only ON content.reading_pictures FOR SELECT TO learniverse_app
        USING (workspace_id = {ADULT})
    """)
    op.execute(f"""
        CREATE POLICY writing ON content.reading_pictures FOR INSERT TO learniverse_owner
        WITH CHECK (workspace_id = {ADULT})
    """)
    op.execute("GRANT SELECT ON content.reading_pictures TO learniverse_app")
    # Like content.write_reading: in the transaction that finishes the job, and before its text.
    op.execute(f"""
        CREATE FUNCTION content.write_picture(job uuid, page integer, content bytea) RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            INSERT INTO content.reading_pictures (workspace_id, reading_id, page, content)
            SELECT readings.workspace_id, readings.id, $2, $3
            FROM ops.jobs
            JOIN content.readings ON readings.workspace_id = jobs.workspace_id AND readings.job_id = jobs.id
            WHERE jobs.id = $1 AND jobs.workspace_id = {ADULT} AND jobs.user_id = (SELECT iam.actor())
              AND jobs.state = 'completed' AND readings.pages IS NULL
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION content.write_picture(uuid, integer, bytea) TO learniverse_worker")
