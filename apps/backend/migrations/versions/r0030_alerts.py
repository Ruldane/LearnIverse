"""A child asks for help, and the owner of the application is told until it worked, see ADR 0049."""

from alembic import op

revision = "0030"
down_revision = "0029"


def upgrade() -> None:
    # No link to the family, the child or the adult: erasing one of them must not erase the alert.
    # No name and no word. next_try: not before this time, as long as sent_at is empty.
    op.execute("""
        CREATE TABLE ops.alerts (
            id uuid PRIMARY KEY DEFAULT uuidv7(),
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            user_id uuid NOT NULL,
            reason text NOT NULL CHECK (reason IN ('hurt', 'very_bad', 'something_else')),
            raised_at timestamptz NOT NULL DEFAULT now(),
            tries integer NOT NULL DEFAULT 0,
            next_try timestamptz NOT NULL DEFAULT now(),
            sent_at timestamptz
        )
    """)
    op.execute("CREATE INDEX alerts_waiting ON ops.alerts (next_try) WHERE sent_at IS NULL")
    op.execute("CREATE INDEX alerts_of_a_child ON ops.alerts (profile_id, raised_at)")
    op.execute("ALTER TABLE ops.alerts ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ops.alerts FORCE ROW LEVEL SECURITY")
    # Nobody has a right on the table. This rule is for the three functions below.
    op.execute("CREATE POLICY through_functions ON ops.alerts TO learniverse_owner USING (true)")
    _raising()
    _sending()


def _raising() -> None:
    op.execute("""
        CREATE FUNCTION ops.raise_alert(reason text) RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            INSERT INTO ops.alerts (workspace_id, profile_id, user_id, reason)
            SELECT iam.allowed_workspace(), iam.acting_profile(), iam.actor(), $1
            WHERE iam.allowed_workspace() IS NOT NULL AND iam.acting_profile() IS NOT NULL
              AND NOT EXISTS (
                SELECT FROM ops.alerts AS before
                WHERE before.profile_id = iam.acting_profile() AND before.reason = $1
                  AND before.raised_at > now() - interval '10 minutes')
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.raise_alert(text) TO learniverse_app")


def _sending() -> None:
    # After 1, 4 and 16 minutes, then every hour, without an end.
    op.execute("""
        CREATE FUNCTION ops.next_alert() RETURNS TABLE (id uuid, raised_at timestamptz, tries integer)
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            UPDATE ops.alerts AS taken
            SET tries = taken.tries + 1,
                next_try = now() + make_interval(mins => least(4 ^ least(taken.tries, 3), 60)::int)
            WHERE taken.id = (
                SELECT next.id FROM ops.alerts AS next
                WHERE next.sent_at IS NULL AND next.next_try <= now()
                ORDER BY next.next_try, next.id LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING taken.id, taken.raised_at, taken.tries
        $$
    """)
    op.execute("""
        CREATE FUNCTION ops.alert_left(id uuid) RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            UPDATE ops.alerts SET sent_at = now() WHERE alerts.id = $1 AND sent_at IS NULL
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.next_alert(), ops.alert_left(uuid) TO learniverse_worker")
