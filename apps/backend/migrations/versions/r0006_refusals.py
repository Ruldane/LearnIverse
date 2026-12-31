"""A trace of the refused calls, see ADR 0012."""

from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    # One line for an hour, not for a call: a client that insists does not fill the disk.
    # The two checks keep free text out, whatever the code sends. No child here, on purpose.
    op.execute("""
        CREATE TABLE ops.refusals (
            hour timestamptz NOT NULL,
            channel text NOT NULL CHECK (channel IN ('http', 'mcp')),
            action text CHECK (action ~ '^[a-z][a-z0-9_]{0,63}$'),
            code text NOT NULL CHECK (code ~ '^[a-z][a-z0-9_]{0,63}$'),
            user_id uuid REFERENCES iam.users ON DELETE CASCADE,
            times bigint NOT NULL DEFAULT 1,
            UNIQUE NULLS NOT DISTINCT (hour, channel, action, code, user_id)
        )
    """)
    op.execute("CREATE INDEX refusals_user_id ON ops.refusals (user_id)")
    # The only way in. The person is the one of the transaction, never an argument.
    op.execute("""
        CREATE FUNCTION ops.record_refusal(channel text, action text, code text) RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$
            DELETE FROM ops.refusals WHERE hour < now() - interval '30 days';
            INSERT INTO ops.refusals AS kept (hour, channel, action, code, user_id)
            VALUES (date_trunc('hour', now(), 'UTC'), $1, $2, $3, iam.actor())
            ON CONFLICT (hour, channel, action, code, user_id) DO UPDATE SET times = kept.times + 1;
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.record_refusal(text, text, text) TO learniverse_app")
