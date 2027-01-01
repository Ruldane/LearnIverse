"""The lesson that a model proposed for a child, for the adults of the family, see ADR 0046."""

from alembic import op

revision = "0027"
down_revision = "0026"

# An adult of the family. Repeated in the functions: they run as the owner of the tables.
ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"
# The draft of this job, for who asked and as long as they have access.
ASKED = f"""
    drafts.workspace_id = jobs.workspace_id AND drafts.job_id = jobs.id
    AND jobs.id = $1 AND jobs.workspace_id = {ADULT} AND jobs.user_id = (SELECT iam.actor())
"""


def upgrade() -> None:
    _table()
    _opening()
    _writing()


def _table() -> None:
    # The choices are the ones of the adult when they asked. Closed lists: no word about a child.
    # The job can go before the lesson that it wrote.
    op.execute("""
        CREATE TABLE content.lesson_drafts (
            workspace_id uuid NOT NULL,
            id uuid NOT NULL,
            profile_id uuid NOT NULL,
            job_id uuid,
            asked_at timestamptz NOT NULL DEFAULT now(),
            language text NOT NULL CHECK (language IN ('en', 'fr')),
            pace text CHECK (pace IN ('rebuild', 'steady', 'accelerate')),
            first_help text CHECK (first_help IN ('question', 'example', 'picture')),
            lesson jsonb CHECK (jsonb_typeof(lesson) = 'object' AND octet_length(lesson::text) <= 20000),
            model text CHECK (length(model) BETWEEN 1 AND 100),
            prompt text CHECK (length(prompt) BETWEEN 1 AND 100),
            CHECK (num_nulls(lesson, model, prompt) IN (0, 3)),
            PRIMARY KEY (workspace_id, id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, job_id) REFERENCES ops.jobs ON DELETE SET NULL (job_id)
        )
    """)
    op.execute(
        "CREATE INDEX lesson_drafts_profile ON content.lesson_drafts (workspace_id, profile_id, id DESC)"
    )
    op.execute("CREATE INDEX lesson_drafts_job ON content.lesson_drafts (workspace_id, job_id)")
    op.execute("ALTER TABLE content.lesson_drafts ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.lesson_drafts FORCE ROW LEVEL SECURITY")
    for name in (
        "adults_only ON content.lesson_drafts TO learniverse_app",
        "finding ON content.lesson_drafts FOR SELECT TO learniverse_owner",
        "writing ON content.lesson_drafts FOR UPDATE TO learniverse_owner",
    ):
        op.execute(f"CREATE POLICY {name} USING (workspace_id = {ADULT})")
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, id, profile_id, job_id, language, pace, first_help)
            ON content.lesson_drafts TO learniverse_app
    """)


def _opening() -> None:
    op.execute(f"""
        CREATE FUNCTION content.open_draft(job uuid, attempt integer)
        RETURNS TABLE (language text, pace text, first_help text)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT drafts.language, drafts.pace, drafts.first_help
            FROM content.lesson_drafts AS drafts, ops.jobs
            WHERE {ASKED} AND jobs.state = 'running' AND jobs.attempts = $2
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION content.open_draft(uuid, integer) TO learniverse_worker")


def _writing() -> None:
    # In the transaction that completes the job, so a completed job without a lesson is this one.
    op.execute(f"""
        CREATE FUNCTION content.write_draft(job uuid, lesson jsonb, model text, prompt text) RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH written AS (
                UPDATE content.lesson_drafts AS drafts SET lesson = $2, model = $3, prompt = $4
                FROM ops.jobs
                WHERE {ASKED} AND jobs.state = 'completed' AND drafts.lesson IS NULL
                RETURNING 1
            ) SELECT EXISTS (SELECT FROM written)
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION content.write_draft(uuid, jsonb, text, text) TO learniverse_worker")
