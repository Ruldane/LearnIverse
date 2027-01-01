"""The text of a document, written once by a worker with a role of its own, see ADR 0028."""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"

WORK = """
    ops.claim_job(text[], double precision), ops.hold_job(uuid, integer, double precision),
    ops.finish_job(uuid, integer), ops.give_up_job(uuid, integer, text, double precision)
"""
# An adult of the family. Repeated in the functions: they run as the owner of the tables.
ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"
# Who asked for this job, as long as they still have access.
ASKED = f"jobs.id = $1 AND jobs.workspace_id = {ADULT} AND jobs.user_id = (SELECT iam.actor())"


def upgrade() -> None:
    _role()
    _table()
    _opening()
    _writing()
    _state()


def _role() -> None:
    if not op.get_bind().execute(sa.text("SELECT to_regrole('learniverse_worker')")).scalar():
        raise RuntimeError(
            "The role learniverse_worker does not exist. Run infra/db/roles.sql first: docs/data/database.md"
        )
    op.execute("GRANT USAGE ON SCHEMA ops, content TO learniverse_worker")
    op.execute(f"REVOKE EXECUTE ON FUNCTION {WORK} FROM learniverse_app")
    op.execute(f"GRANT EXECUTE ON FUNCTION {WORK} TO learniverse_worker")


def _table() -> None:
    # A failed reading stays, and a new one is made: a text that somebody corrects never changes under them.
    # The job can go before the text that it wrote.
    op.execute("""
        CREATE TABLE content.readings (
            workspace_id uuid NOT NULL,
            id uuid NOT NULL,
            document_id uuid NOT NULL,
            job_id uuid,
            asked_at timestamptz NOT NULL DEFAULT now(),
            pages jsonb CHECK (jsonb_typeof(pages) = 'array' AND jsonb_array_length(pages) BETWEEN 1 AND 150),
            PRIMARY KEY (workspace_id, id),
            FOREIGN KEY (workspace_id, document_id) REFERENCES content.documents ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, job_id) REFERENCES ops.jobs ON DELETE SET NULL (job_id)
        )
    """)
    op.execute("CREATE INDEX readings_document ON content.readings (workspace_id, document_id, id DESC)")
    op.execute("CREATE INDEX readings_job ON content.readings (workspace_id, job_id)")
    op.execute("ALTER TABLE content.readings ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.readings FORCE ROW LEVEL SECURITY")
    for name, rule in (
        ("adults_only ON content.readings TO learniverse_app", "USING"),
        ("finding ON content.readings FOR SELECT TO learniverse_owner", "USING"),
        ("writing ON content.readings FOR UPDATE TO learniverse_owner", "USING"),
        ("opening ON content.documents FOR SELECT TO learniverse_owner", "USING"),
    ):
        op.execute(f"CREATE POLICY {name} {rule} (workspace_id = {ADULT})")
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, id, document_id, job_id) ON content.readings TO learniverse_app
    """)


def _opening() -> None:
    op.execute(f"""
        CREATE FUNCTION content.open_document(job uuid, attempt integer)
        RETURNS TABLE (kind text, content bytea)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT documents.kind, documents.content
            FROM ops.jobs
            JOIN content.readings ON readings.workspace_id = jobs.workspace_id AND readings.job_id = jobs.id
            JOIN content.documents ON documents.workspace_id = readings.workspace_id
                AND documents.id = readings.document_id
            WHERE {ASKED} AND jobs.state = 'running' AND jobs.attempts = $2
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION content.open_document(uuid, integer) TO learniverse_worker")


def _writing() -> None:
    # A job is completed in the transaction that writes its text, so a completed job without a text
    # is the one that this transaction has just completed.
    op.execute(f"""
        CREATE FUNCTION content.write_reading(job uuid, pages jsonb) RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH written AS (
                UPDATE content.readings SET pages = $2
                FROM ops.jobs
                WHERE readings.workspace_id = jobs.workspace_id AND readings.job_id = jobs.id
                  AND {ASKED} AND jobs.state = 'completed' AND readings.pages IS NULL
                RETURNING 1
            ) SELECT EXISTS (SELECT FROM written)
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION content.write_reading(uuid, jsonb) TO learniverse_worker")


def _state() -> None:
    # For the other adults too: `follow_job` answers the person who asked only. Jobs of a child stay out.
    op.execute(f"""
        CREATE FUNCTION ops.job_state(id uuid) RETURNS TABLE (state text, failure text)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT jobs.state, jobs.failure FROM ops.jobs
            WHERE jobs.id = $1 AND jobs.profile_id IS NULL AND jobs.workspace_id = {ADULT}
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.job_state(uuid) TO learniverse_app")
