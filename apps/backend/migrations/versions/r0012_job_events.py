"""The history of a job, for the person who asked for it, see ADR 0018."""

from alembic import op

revision = "0012"
down_revision = "0011"


def upgrade() -> None:
    # Codes and times only, like the job itself.
    # The time is read while the job is locked, so it follows the numbers.
    op.execute("""
        CREATE TABLE ops.job_events (
            workspace_id uuid NOT NULL,
            job_id uuid NOT NULL,
            number integer NOT NULL,
            state text NOT NULL,
            attempt smallint NOT NULL,
            failure text,
            happened_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY (workspace_id, job_id, number),
            FOREIGN KEY (workspace_id, job_id) REFERENCES ops.jobs ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE ops.job_events ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ops.job_events FORCE ROW LEVEL SECURITY")
    # No rule to change or erase one, and none for the application: it has no right on the table.
    op.execute("CREATE POLICY reading ON ops.job_events FOR SELECT TO learniverse_owner USING (true)")
    op.execute("CREATE POLICY adding ON ops.job_events FOR INSERT TO learniverse_owner WITH CHECK (true)")
    _writing()
    _following()


def _writing() -> None:
    # The change that starts this holds the row of the job until its end: two events never take
    # the same number, and number 3 is never visible before number 2.
    op.execute("""
        CREATE FUNCTION ops.tell_job() RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
        BEGIN
            INSERT INTO ops.job_events (workspace_id, job_id, number, state, attempt, failure)
            SELECT NEW.workspace_id, NEW.id, coalesce(max(number), 0) + 1,
                   NEW.state, NEW.attempts, NEW.failure
            FROM ops.job_events WHERE workspace_id = NEW.workspace_id AND job_id = NEW.id;
            RETURN NULL;
        END
        $$
    """)
    op.execute("""
        CREATE TRIGGER tell_asked AFTER INSERT ON ops.jobs FOR EACH ROW EXECUTE FUNCTION ops.tell_job()
    """)
    op.execute("""
        CREATE TRIGGER tell_moved AFTER UPDATE ON ops.jobs FOR EACH ROW
        WHEN ((OLD.state, OLD.attempts) IS DISTINCT FROM (NEW.state, NEW.attempts))
        EXECUTE FUNCTION ops.tell_job()
    """)


def _following() -> None:
    # No row: no such job for this person. One row without a number: nothing new.
    op.execute("""
        CREATE FUNCTION ops.follow_job(id uuid, after integer)
        RETURNS TABLE (finished boolean, number integer, state text, attempt smallint, failure text,
                       happened_at timestamptz)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT jobs.state IN ('completed', 'failed'),
                   event.number, event.state, event.attempt, event.failure, event.happened_at
            FROM ops.jobs LEFT JOIN ops.job_events AS event
                ON event.workspace_id = jobs.workspace_id AND event.job_id = jobs.id AND event.number > $2
            WHERE jobs.id = $1
              AND jobs.workspace_id = (SELECT iam.allowed_workspace()) AND jobs.user_id = (SELECT iam.actor())
              AND jobs.profile_id IS NOT DISTINCT FROM (SELECT iam.acting_profile())
            ORDER BY event.number
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION ops.follow_job(uuid, integer) TO learniverse_app")
