"""A ceiling is in money: each call has a cost, in millionths of a dollar, see ADR 0042."""

from alembic import op

revision = "0026"
down_revision = "0025"

OWN = """
    workspace_id = (SELECT iam.allowed_workspace()) AND user_id = (SELECT iam.actor())
    AND profile_id IS NOT DISTINCT FROM (SELECT iam.acting_profile())
"""
OLD_OPEN = "ops.open_call(uuid, integer, text, text, text, text, integer, bigint, bigint)"
OLD_CLOSE = "ops.close_call(uuid, text, text, text, integer, integer, text)"
OPEN = "ops.open_call(uuid, integer, text, text, text, text, integer, bigint, bigint, bigint)"
CLOSE = "ops.close_call(uuid, text, text, text, integer, integer, text, bigint)"


def upgrade() -> None:
    _costs()
    # No job of an earlier release calls them, so nothing needs the old ones next to the new ones.
    op.execute(f"DROP FUNCTION {OLD_OPEN}, {OLD_CLOSE}")
    _opening()
    _closing()
    op.execute(f"GRANT EXECUTE ON FUNCTION {OPEN}, {CLOSE} TO learniverse_worker")


def _costs() -> None:
    op.execute("""
        ALTER TABLE ops.model_calls
            ADD COLUMN most_cost bigint CHECK (most_cost >= 0),
            ADD COLUMN known_cost bigint CHECK (known_cost >= 0)
    """)
    # A line without a price counts at the most: every token as a written one, at 20 dollars for a million.
    op.execute("ALTER TABLE ops.model_calls NO FORCE ROW LEVEL SECURITY")
    op.execute("UPDATE ops.model_calls SET most_cost = most_tokens::bigint * 20")
    op.execute("ALTER TABLE ops.model_calls FORCE ROW LEVEL SECURITY")
    op.execute("""
        ALTER TABLE ops.model_calls
            ALTER COLUMN most_cost SET NOT NULL,
            ADD COLUMN cost bigint NOT NULL GENERATED ALWAYS AS (CASE outcome
                WHEN 'unknown' THEN most_cost WHEN 'unavailable' THEN 0
                ELSE coalesce(known_cost, most_cost) END) STORED
    """)


def _opening() -> None:
    # No row: this attempt does not hold the job, or the person lost access.
    op.execute(f"""
        CREATE FUNCTION ops.open_call(
            job uuid, attempt integer, step text, asked text, purpose text, prompt text, most integer,
            most_cost bigint, family_limit bigint, limit_of_all bigint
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
            -- One order at a time from here: two that count together would both see the last cents.
            PERFORM pg_advisory_xact_lock(hashtextextended('ops.model_calls', 0));
            DELETE FROM ops.model_calls WHERE created_at < now() - interval '90 days';
            SELECT coalesce(sum(cost) FILTER (WHERE workspace_id = home), 0), coalesce(sum(cost), 0)
            INTO family, everybody
            FROM ops.model_calls WHERE created_at > now() - interval '24 hours';
            IF family + $8 > $9 THEN
                verdict := 'family_budget_spent';
                RETURN NEXT;
                RETURN;
            END IF;
            IF everybody + $8 > $10 THEN
                verdict := 'budget_spent';
                RETURN NEXT;
                RETURN;
            END IF;
            INSERT INTO ops.model_calls (workspace_id, purpose, prompt, most_tokens, most_cost)
            VALUES (home, $5, $6, $7, $8) RETURNING id INTO sent;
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
            input_tokens integer, output_tokens integer, answer text, known_cost bigint
        ) RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH told AS (
                UPDATE ops.model_calls
                SET outcome = $2, provider = $3, model = $4, input_tokens = $5, output_tokens = $6,
                    known_cost = $8
                WHERE id = $1 AND outcome = 'unknown' RETURNING id
            )
            UPDATE ops.model_steps SET answer = $7 FROM told WHERE call_id = told.id
        $$
    """)
