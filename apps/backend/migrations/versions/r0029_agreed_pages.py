"""An adult says yes to one page, its words and who receives them, see ADR 0048."""

from alembic import op

revision = "0029"
down_revision = "0028"

# An adult of the family. Repeated in the functions: they run as the owner of the tables.
ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"
# The draft of this job, for who asked and as long as they have access.
ASKED = f"""
    drafts.workspace_id = jobs.workspace_id AND drafts.job_id = jobs.id
    AND jobs.id = $1 AND jobs.workspace_id = {ADULT} AND jobs.user_id = (SELECT iam.actor())
"""
WORKER = "learniverse_worker"


def upgrade() -> None:
    _text()
    _agreements()
    _drafts()
    _opening()
    _writing()


def _text() -> None:
    # Not a privileged function: the policies of the tables apply to whoever asks. NULL without a line.
    op.execute("""
        CREATE FUNCTION search.text_of(space uuid, reading uuid, page integer) RETURNS text
        LANGUAGE sql STABLE SET search_path = '' AS $$
            SELECT string_agg(text, E'\\n' ORDER BY line) FROM search.lines_of($1, $2, $3)
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION search.text_of(uuid, uuid, integer) TO learniverse_app")


def _agreements() -> None:
    # The words that the adult had in front of them. They never change: another text is another yes.
    # agreed_by: to be able to say who agreed. No page shows it. It goes with the account.
    op.execute("""
        CREATE TABLE content.page_agreements (
            workspace_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT uuidv7(),
            profile_id uuid NOT NULL,
            reading_id uuid NOT NULL,
            page smallint NOT NULL CHECK (page BETWEEN 0 AND 149),
            text text NOT NULL CHECK (octet_length(text) BETWEEN 1 AND 3000),
            recipient text NOT NULL CHECK (length(recipient) BETWEEN 1 AND 100),
            agreed_by uuid DEFAULT iam.actor() REFERENCES iam.users ON DELETE SET NULL,
            agreed_at timestamptz NOT NULL DEFAULT now(),
            taken_back_at timestamptz,
            PRIMARY KEY (workspace_id, id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, reading_id) REFERENCES content.readings ON DELETE CASCADE
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX one_yes_for_a_page ON content.page_agreements (workspace_id, reading_id, page)
        WHERE taken_back_at IS NULL
    """)
    op.execute("CREATE INDEX page_agreements_profile ON content.page_agreements (workspace_id, profile_id)")
    op.execute("CREATE INDEX page_agreements_user ON content.page_agreements (agreed_by)")
    op.execute("ALTER TABLE content.page_agreements ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.page_agreements FORCE ROW LEVEL SECURITY")
    for name in (
        "adults_only ON content.page_agreements TO learniverse_app",
        "finding ON content.page_agreements FOR SELECT TO learniverse_owner",
    ):
        op.execute(f"CREATE POLICY {name} USING (workspace_id = {ADULT})")
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, profile_id, reading_id, page, text, recipient),
            UPDATE (taken_back_at) ON content.page_agreements TO learniverse_app
    """)


def _drafts() -> None:
    # The yeses on which a draft was asked. One that is missing later was erased with its document.
    op.execute("""
        ALTER TABLE content.lesson_drafts
            ADD agreements uuid[] NOT NULL DEFAULT '{}' CHECK (cardinality(agreements) <= 4)
    """)
    op.execute("GRANT INSERT (agreements) ON content.lesson_drafts TO learniverse_app")
    # The pages, or NULL as soon as one of them was taken back, corrected or erased.
    op.execute("""
        CREATE FUNCTION content.pages_of(space uuid, agreements uuid[]) RETURNS jsonb
        LANGUAGE sql STABLE SET search_path = '' AS $$
            SELECT CASE WHEN count(*) = cardinality($2) THEN
                coalesce(jsonb_agg(jsonb_build_object('id', yes.id, 'text', yes.text) ORDER BY yes.id), '[]')
            END
            FROM content.page_agreements AS yes
            WHERE yes.workspace_id = $1 AND yes.id = ANY ($2) AND yes.taken_back_at IS NULL
              AND yes.text = search.text_of(yes.workspace_id, yes.reading_id, yes.page)
        $$
    """)


def _opening() -> None:
    op.execute("DROP FUNCTION content.open_draft(uuid, integer)")
    op.execute(f"""
        CREATE FUNCTION content.open_draft(job uuid, attempt integer)
        RETURNS TABLE (language text, pace text, first_help text, pages jsonb, recipient text)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT drafts.language, drafts.pace, drafts.first_help,
                   content.pages_of(drafts.workspace_id, drafts.agreements), (
                       SELECT min(yes.recipient) FROM content.page_agreements AS yes
                       WHERE yes.workspace_id = drafts.workspace_id AND yes.id = ANY (drafts.agreements)
                   )
            FROM content.lesson_drafts AS drafts, ops.jobs
            WHERE {ASKED} AND jobs.state = 'running' AND jobs.attempts = $2
        $$
    """)
    op.execute(f"GRANT EXECUTE ON FUNCTION content.open_draft(uuid, integer) TO {WORKER}")


def _writing() -> None:
    # In the transaction that completes the job, so a completed job without a lesson is this one.
    op.execute(f"""
        CREATE FUNCTION content.keep_draft(job uuid, lesson jsonb, model text, prompt text) RETURNS text
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH waiting AS (
                SELECT drafts.workspace_id, drafts.id,
                       content.pages_of(drafts.workspace_id, drafts.agreements) IS NOT NULL AS agreed
                FROM content.lesson_drafts AS drafts, ops.jobs
                WHERE {ASKED} AND jobs.state = 'completed' AND drafts.lesson IS NULL
            ), written AS (
                UPDATE content.lesson_drafts AS drafts SET lesson = $2, model = $3, prompt = $4
                FROM waiting
                WHERE drafts.workspace_id = waiting.workspace_id AND drafts.id = waiting.id
                  AND waiting.agreed AND drafts.lesson IS NULL
                RETURNING 1
            ) SELECT CASE WHEN EXISTS (SELECT FROM written) THEN 'written'
                          WHEN EXISTS (SELECT FROM waiting WHERE NOT agreed) THEN 'taken_back'
                          ELSE 'gone' END
        $$
    """)
    op.execute(f"GRANT EXECUTE ON FUNCTION content.keep_draft(uuid, jsonb, text, text) TO {WORKER}")
    # For a worker of the previous release, which reads yes or no. It is under the same rule.
    op.execute("""
        CREATE OR REPLACE FUNCTION content.write_draft(job uuid, lesson jsonb, model text, prompt text)
        RETURNS boolean LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            SELECT content.keep_draft($1, $2, $3, $4) = 'written'
        $$
    """)
