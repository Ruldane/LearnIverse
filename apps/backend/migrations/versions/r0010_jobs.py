"""Jobs that are finished once, even when their worker is stopped, see ADR 0016."""

from alembic import op

revision = "0010"
down_revision = "0009"

# Who asked, as long as they still have access.
# Repeated in the policies: a function that forgets it writes nothing.
OWN = """
    workspace_id = (SELECT iam.allowed_workspace()) AND user_id = (SELECT iam.actor())
    AND profile_id IS NOT DISTINCT FROM (SELECT iam.acting_profile())
"""


def upgrade() -> None:
    _table()
    _rules()
    _asking()
    _claiming()
    _ending()


def _table() -> None:
    # Identifiers and codes only. What a job is about stays in the table of its module, behind its rules.
    # due_at: not before this time when queued, the end of the lease when running.
    op.execute("""
        CREATE TABLE ops.jobs (
            workspace_id uuid NOT NULL REFERENCES iam.workspaces ON DELETE CASCADE,
            id uuid NOT NULL DEFAULT uuidv7(),
            user_id uuid NOT NULL REFERENCES iam.users ON DELETE CASCADE,
            profile_id uuid,
            kind text NOT NULL CHECK (kind ~ '^[a-z][a-z0-9_]{0,63}$'),
            target uuid NOT NULL,
            state text NOT NULL DEFAULT 'queued'
                CHECK (state IN ('queued', 'running', 'completed', 'failed')),
            attempts smallint NOT NULL DEFAULT 0,
            due_at timestamptz NOT NULL DEFAULT now(),
            failure text CHECK (failure ~ '^[a-z][a-z0-9_]{0,63}$'),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE,
            UNIQUE NULLS NOT DISTINCT (workspace_id, profile_id, user_id, kind, target)
        )
    """)
    op.execute("CREATE INDEX jobs_user_id ON ops.jobs (user_id)")
    op.execute("CREATE INDEX jobs_waiting ON ops.jobs (due_at, id) WHERE state IN ('queued', 'running')")


def _rules() -> None:
    op.execute("ALTER TABLE ops.jobs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ops.jobs FORCE ROW LEVEL SECURITY")
    # No rule for the application: it has no right on the table. These bind the functions below.
    op.execute("CREATE POLICY finding ON ops.jobs FOR SELECT TO learniverse_owner USING (true)")
    op.execute(f"CREATE POLICY asking ON ops.jobs FOR INSERT TO learniverse_owner WITH CHECK ({OWN})")
    # A finished job never moves again. Only the person who asked can complete one.
    op.execute(f"""
        CREATE POLICY moving ON ops.jobs FOR UPDATE TO learniverse_owner
        USING (state IN ('queued', 'running')) WITH CHECK (state <> 'completed' OR ({OWN}))
    """)


def _asking() -> None:
    op.execute(f"""
        CREATE FUNCTION ops.ask_job(kind text, target uuid) RETURNS uuid
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            INSERT INTO ops.jobs (workspace_id, user_id, profile_id, kind, target)
            SELECT iam.allowed_workspace(), iam.actor(), iam.acting_profile(), $1, $2
            WHERE iam.allowed_workspace() IS NOT NULL
            ON CONFLICT DO NOTHING;
            SELECT id FROM ops.jobs WHERE jobs.kind = $1 AND jobs.target = $2 AND {OWN};
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.ask_job(text, uuid) TO learniverse_app")


def _claiming() -> None:
    # A worker does not know yet for whom it will work: it learns identifiers, nothing else.
    # The number of the attempt grows at each claim. It is what an old worker no longer has.
    op.execute("""
        CREATE FUNCTION ops.claim_job(kinds text[], lease double precision)
        RETURNS TABLE (id uuid, user_id uuid, workspace_id uuid, profile_id uuid,
                       kind text, target uuid, attempt smallint)
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            UPDATE ops.jobs SET state = 'failed', failure = 'worker_lost'
            WHERE (jobs.workspace_id, jobs.id) IN (
                SELECT lost.workspace_id, lost.id FROM ops.jobs AS lost
                WHERE lost.state = 'running' AND lost.attempts >= 3 AND lost.due_at <= now()
                FOR UPDATE SKIP LOCKED
            );
            UPDATE ops.jobs AS taken
            SET state = 'running', attempts = taken.attempts + 1, failure = NULL,
                due_at = now() + make_interval(secs => $2)
            WHERE (taken.workspace_id, taken.id) = (
                SELECT next.workspace_id, next.id FROM ops.jobs AS next
                WHERE next.state IN ('queued', 'running') AND next.due_at <= now() AND next.kind = ANY ($1)
                ORDER BY next.due_at, next.id LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING taken.id, taken.user_id, taken.workspace_id, taken.profile_id,
                      taken.kind, taken.target, taken.attempts;
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.claim_job(text[], double precision) TO learniverse_app")


def _ending() -> None:
    mine = f"id = $1 AND attempts = $2 AND state = 'running' AND {OWN}"
    op.execute(f"""
        CREATE FUNCTION ops.hold_job(id uuid, attempt integer, lease double precision) RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH held AS (
                UPDATE ops.jobs SET due_at = now() + make_interval(secs => $3) WHERE {mine} RETURNING 1
            ) SELECT EXISTS (SELECT FROM held)
        $$
    """)
    op.execute(f"""
        CREATE FUNCTION ops.finish_job(id uuid, attempt integer) RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH finished AS (
                UPDATE ops.jobs SET state = 'completed' WHERE {mine} RETURNING 1
            ) SELECT EXISTS (SELECT FROM finished)
        $$
    """)
    # Works without access: a job whose person was removed must end too. It can never complete one.
    op.execute("""
        CREATE FUNCTION ops.give_up_job(id uuid, attempt integer, failure text, retry_in double precision)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            UPDATE ops.jobs
            SET state = CASE WHEN $4 IS NULL OR jobs.attempts >= 3 THEN 'failed' ELSE 'queued' END,
                failure = $3, due_at = now() + make_interval(secs => coalesce($4, 0))
            WHERE jobs.id = $1 AND jobs.attempts = $2 AND jobs.state = 'running'
        $$
    """)
    op.execute("""
        GRANT EXECUTE ON FUNCTION
            ops.hold_job(uuid, integer, double precision), ops.finish_job(uuid, integer),
            ops.give_up_job(uuid, integer, text, double precision) TO learniverse_app
    """)
