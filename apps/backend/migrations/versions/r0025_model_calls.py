"""A call to a model is written before it is sent, and counts at its most until it is known, see ADR 0038."""

from alembic import op

revision = "0025"
down_revision = "0024"

CODE = "'^[a-z][a-z0-9_]{0,63}$'"
OWN = """
    workspace_id = (SELECT iam.allowed_workspace()) AND user_id = (SELECT iam.actor())
    AND profile_id IS NOT DISTINCT FROM (SELECT iam.acting_profile())
"""
OPEN = "ops.open_call(uuid, integer, text, text, text, text, integer, bigint, bigint)"
CLOSE = "ops.close_call(uuid, text, text, text, integer, integer, text)"


def upgrade() -> None:
    _tables()
    _rules()
    _opening()
    _closing()
    _forgetting()
    op.execute(f"GRANT EXECUTE ON FUNCTION {OPEN}, {CLOSE} TO learniverse_worker")


def _tables() -> None:
    # What was spent. It names nobody, and it outlives the family: erasing one must not give its tokens back.
    op.execute(f"""
        CREATE TABLE ops.model_calls (
            id uuid PRIMARY KEY DEFAULT uuidv7(),
            workspace_id uuid REFERENCES iam.workspaces ON DELETE SET NULL,
            purpose text NOT NULL CHECK (purpose ~ {CODE}),
            prompt text NOT NULL CHECK (prompt ~ '^[a-z][a-z-]{{0,39}}/[0-9]+[.][0-9]+[.][0-9]+$'),
            most_tokens integer NOT NULL CHECK (most_tokens > 0),
            outcome text NOT NULL DEFAULT 'unknown'
                CHECK (outcome IN ('unknown', 'unavailable', 'ok', 'refused', 'incomplete')),
            provider text NOT NULL DEFAULT 'none' CHECK (length(provider) BETWEEN 1 AND 100),
            model text NOT NULL DEFAULT 'none' CHECK (length(model) BETWEEN 1 AND 100),
            input_tokens integer CHECK (input_tokens >= 0),
            output_tokens integer CHECK (output_tokens >= 0),
            tokens integer NOT NULL GENERATED ALWAYS AS (CASE outcome
                WHEN 'unknown' THEN most_tokens WHEN 'unavailable' THEN 0
                ELSE input_tokens + output_tokens END) STORED,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX model_calls_created_at ON ops.model_calls (created_at)")
    op.execute("CREATE INDEX model_calls_workspace_id ON ops.model_calls (workspace_id)")
    # What a step of a job asked, as a digest, and what it got. It goes with the job.
    op.execute(f"""
        CREATE TABLE ops.model_steps (
            workspace_id uuid NOT NULL,
            job_id uuid NOT NULL,
            step text NOT NULL CHECK (step ~ {CODE}),
            asked text NOT NULL CHECK (asked ~ '^[0-9a-f]{{64}}$'),
            call_id uuid NOT NULL REFERENCES ops.model_calls ON DELETE CASCADE,
            answer text,
            PRIMARY KEY (workspace_id, job_id, step),
            FOREIGN KEY (workspace_id, job_id) REFERENCES ops.jobs ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX model_steps_call_id ON ops.model_steps (call_id)")


def _rules() -> None:
    # No rule for the application or the worker: they have no right on the tables. These bind the functions.
    for table in ("ops.model_calls", "ops.model_steps"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY finding ON {table} FOR SELECT TO learniverse_owner USING (true)")
        op.execute(f"CREATE POLICY erasing ON {table} FOR DELETE TO learniverse_owner USING (true)")
        op.execute(f"""
            CREATE POLICY adding ON {table} FOR INSERT TO learniverse_owner
            WITH CHECK (workspace_id = (SELECT iam.allowed_workspace()))
        """)
    # The count is corrected even when the person lost access during the call. The answer is then not kept.
    op.execute("""
        CREATE POLICY correcting ON ops.model_calls FOR UPDATE TO learniverse_owner
        USING (outcome = 'unknown') WITH CHECK (true)
    """)
    op.execute("""
        CREATE POLICY answering ON ops.model_steps FOR UPDATE TO learniverse_owner
        USING (workspace_id = (SELECT iam.allowed_workspace()))
    """)


def _opening() -> None:
    # No row: this attempt does not hold the job, or the person lost access.
    op.execute(f"""
        CREATE FUNCTION ops.open_call(
            job uuid, attempt integer, step text, asked text, purpose text, prompt text, most integer,
            family_limit bigint, limit_of_all bigint
        ) RETURNS TABLE (verdict text, call_id uuid, outcome text, provider text, model text,
                         input_tokens integer, output_tokens integer, answer text)
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        #variable_conflict use_column
        DECLARE
            home uuid;
            before record;
            family bigint;
            everybody bigint;
            sent uuid;
        BEGIN
            SELECT workspace_id INTO home FROM ops.jobs
            WHERE id = $1 AND attempts = $2 AND state = 'running' AND {OWN} FOR UPDATE;
            IF NOT FOUND THEN
                RETURN;
            END IF;
            SELECT steps.asked, steps.answer, calls.* INTO before
            FROM ops.model_steps AS steps JOIN ops.model_calls AS calls ON calls.id = steps.call_id
            WHERE steps.workspace_id = home AND steps.job_id = $1 AND steps.step = $3;
            IF FOUND AND before.outcome <> 'unavailable' THEN
                RETURN QUERY SELECT CASE WHEN before.asked = $4 THEN 'kept' ELSE 'order_changed' END,
                    before.id, before.outcome, before.provider, before.model,
                    before.input_tokens, before.output_tokens, before.answer;
                RETURN;
            END IF;
            -- One order at a time from here: two that count together would both see the last tokens.
            PERFORM pg_advisory_xact_lock(hashtextextended('ops.model_calls', 0));
            DELETE FROM ops.model_calls WHERE created_at < now() - interval '90 days';
            SELECT coalesce(sum(tokens) FILTER (WHERE workspace_id = home), 0), coalesce(sum(tokens), 0)
            INTO family, everybody
            FROM ops.model_calls WHERE created_at > now() - interval '24 hours';
            IF family + $7 > $8 THEN
                verdict := 'family_tokens_spent';
                RETURN NEXT;
                RETURN;
            END IF;
            IF everybody + $7 > $9 THEN
                verdict := 'tokens_spent';
                RETURN NEXT;
                RETURN;
            END IF;
            INSERT INTO ops.model_calls (workspace_id, purpose, prompt, most_tokens)
            VALUES (home, $5, $6, $7) RETURNING id INTO sent;
            INSERT INTO ops.model_steps (workspace_id, job_id, step, asked, call_id)
            VALUES (home, $1, $3, $4, sent)
            ON CONFLICT (workspace_id, job_id, step)
                DO UPDATE SET asked = excluded.asked, call_id = excluded.call_id;
            verdict := 'sent';
            call_id := sent;
            RETURN NEXT;
        END
        $$
    """)


def _closing() -> None:
    # Once: what is known is never changed. An old attempt may still say what was paid.
    op.execute("""
        CREATE FUNCTION ops.close_call(
            call uuid, outcome text, provider text, model text,
            input_tokens integer, output_tokens integer, answer text
        ) RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH told AS (
                UPDATE ops.model_calls
                SET outcome = $2, provider = $3, model = $4, input_tokens = $5, output_tokens = $6
                WHERE id = $1 AND outcome = 'unknown' RETURNING id
            )
            UPDATE ops.model_steps SET answer = $7 FROM told WHERE call_id = told.id
        $$
    """)


def _forgetting() -> None:
    op.execute("""
        CREATE FUNCTION ops.forget_answers() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        BEGIN
            DELETE FROM ops.model_steps WHERE workspace_id = NEW.workspace_id AND job_id = NEW.id;
            RETURN NULL;
        END
        $$
    """)
    op.execute("""
        CREATE TRIGGER forget_answers AFTER UPDATE ON ops.jobs FOR EACH ROW
        WHEN (NEW.state IN ('completed', 'failed')) EXECUTE FUNCTION ops.forget_answers()
    """)
