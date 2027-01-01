"""The owner of the application reads the alerts and marks them, see ADR 0050."""

from alembic import op

revision = "0031"
down_revision = "0030"


def upgrade() -> None:
    _owner()
    op.execute("ALTER TABLE ops.alerts ADD COLUMN read_at timestamptz")
    _reading()
    _sending()


def _owner() -> None:
    # One row at most. No process has a right on it: a command of the operator writes it.
    op.execute("""
        CREATE TABLE iam.owner (
            only_one boolean PRIMARY KEY DEFAULT true CHECK (only_one),
            user_id uuid NOT NULL REFERENCES iam.users ON DELETE CASCADE,
            named_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    # Never in the session of a child, even on the browser of the owner.
    op.execute("""
        CREATE FUNCTION iam.is_owner() RETURNS boolean
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT iam.acting_profile() IS NULL AND EXISTS (
                SELECT FROM iam.owner JOIN iam.users ON users.id = owner.user_id
                WHERE owner.user_id = iam.actor() AND users.status = 'active')
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION iam.is_owner() TO learniverse_app")


def _reading() -> None:
    # For the function below only: the nickname of a child who asked for help, and of no other.
    op.execute("""
        CREATE POLICY asked_for_help ON learn.profiles FOR SELECT TO learniverse_owner USING (
            (SELECT iam.is_owner()) AND EXISTS (SELECT FROM ops.alerts WHERE alerts.profile_id = profiles.id))
    """)
    # All those to read, then the last fifty that were. alias and account are empty once they are erased.
    op.execute("""
        CREATE FUNCTION ops.read_alerts() RETURNS TABLE (id uuid, raised_at timestamptz, reason text,
            alias text, account text, sent_at timestamptz, read_at timestamptz)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            WITH shown AS (
                (SELECT * FROM ops.alerts AS waiting WHERE waiting.read_at IS NULL)
                UNION ALL
                (SELECT * FROM ops.alerts AS known WHERE known.read_at IS NOT NULL
                 ORDER BY known.raised_at DESC LIMIT 50)
            )
            SELECT shown.id, shown.raised_at, shown.reason, profiles.alias, users.subject,
                shown.sent_at, shown.read_at
            FROM shown LEFT JOIN learn.profiles ON profiles.id = shown.profile_id
            LEFT JOIN iam.users ON users.id = shown.user_id
            WHERE iam.is_owner()
            ORDER BY shown.read_at IS NOT NULL, shown.raised_at DESC, shown.id
        $$
    """)
    op.execute("""
        CREATE FUNCTION ops.mark_alert(id uuid) RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            WITH marked AS (
                UPDATE ops.alerts SET read_at = coalesce(alerts.read_at, now())
                WHERE alerts.id = $1 AND iam.is_owner() RETURNING 1
            ) SELECT EXISTS (SELECT FROM marked)
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.read_alerts(), ops.mark_alert(uuid) TO learniverse_app")


def _sending() -> None:
    # The same as in 0030, except that an alert that was read needs no letter.
    op.execute("""
        CREATE OR REPLACE FUNCTION ops.next_alert()
        RETURNS TABLE (id uuid, raised_at timestamptz, tries integer)
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            UPDATE ops.alerts AS taken
            SET tries = taken.tries + 1,
                next_try = now() + make_interval(mins => least(4 ^ least(taken.tries, 3), 60)::int)
            WHERE taken.id = (
                SELECT next.id FROM ops.alerts AS next
                WHERE next.sent_at IS NULL AND next.read_at IS NULL AND next.next_try <= now()
                ORDER BY next.next_try, next.id LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING taken.id, taken.raised_at, taken.tries
        $$
    """)
