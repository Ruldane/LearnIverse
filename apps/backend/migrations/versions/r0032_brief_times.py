"""What an adult said can end, wait, or go back to what it was, see ADR 0053."""

from alembic import op

revision = "0032"
down_revision = "0031"


def upgrade() -> None:
    op.execute("ALTER TABLE learn.briefs ADD until date, ADD paused boolean NOT NULL DEFAULT false")
    op.execute("GRANT INSERT (until, paused), UPDATE (until, paused) ON learn.briefs TO learniverse_app")
    _what_counts()
    _before()


def _what_counts() -> None:
    """The one rule that says if the answers are used. Its days are those of the lessons, in UTC."""
    op.execute("""
        CREATE FUNCTION learn.counts(until date, paused boolean) RETURNS boolean
        LANGUAGE sql STABLE SET search_path = '' AS $$
            SELECT NOT $2 AND ($1 IS NULL OR $1 >= (now() AT TIME ZONE 'UTC')::date)
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION learn.counts(date, boolean) TO learniverse_app")
    op.execute("""
        CREATE OR REPLACE FUNCTION learn.starting_pace(subject text) RETURNS text
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT pace FROM learn.briefs WHERE briefs.subject = $1 AND learn.counts(until, paused)
        $$
    """)


def _before() -> None:
    # The key keeps the same answers from being there twice. They go with the brief, so an erasure takes all.
    op.execute("""
        CREATE TABLE learn.former_briefs (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            subject text NOT NULL,
            pace text NOT NULL,
            first_help text NOT NULL,
            minutes smallint NOT NULL,
            replaced_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY (workspace_id, profile_id, subject, pace, first_help, minutes),
            FOREIGN KEY (workspace_id, profile_id, subject) REFERENCES learn.briefs ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE learn.former_briefs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.former_briefs FORCE ROW LEVEL SECURITY")
    # The same rule for who reads and for the trigger, which alone writes: an adult, in their own family.
    op.execute("""
        CREATE POLICY adults_only ON learn.former_briefs TO learniverse_app, learniverse_owner
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL)
    """)
    op.execute("GRANT SELECT ON learn.former_briefs TO learniverse_app")
    op.execute("""
        CREATE FUNCTION learn.keep_former_brief() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
        BEGIN
            DELETE FROM learn.former_briefs
            WHERE (workspace_id, profile_id, subject) = (OLD.workspace_id, OLD.profile_id, OLD.subject)
              AND (pace, first_help, minutes) = (NEW.pace, NEW.first_help, NEW.minutes);
            INSERT INTO learn.former_briefs (workspace_id, profile_id, subject, pace, first_help, minutes)
            VALUES (OLD.workspace_id, OLD.profile_id, OLD.subject, OLD.pace, OLD.first_help, OLD.minutes);
            -- Five are kept. With fewer, the fifth is null and nothing goes.
            DELETE FROM learn.former_briefs
            WHERE (workspace_id, profile_id, subject) = (OLD.workspace_id, OLD.profile_id, OLD.subject)
              AND replaced_at < (
                  SELECT kept.replaced_at FROM learn.former_briefs AS kept
                  WHERE (kept.workspace_id, kept.profile_id, kept.subject)
                      = (OLD.workspace_id, OLD.profile_id, OLD.subject)
                  ORDER BY kept.replaced_at DESC OFFSET 4 LIMIT 1
              );
            RETURN NULL;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER keep_former AFTER UPDATE ON learn.briefs FOR EACH ROW
        WHEN ((OLD.pace, OLD.first_help, OLD.minutes)
              IS DISTINCT FROM (NEW.pace, NEW.first_help, NEW.minutes))
        EXECUTE FUNCTION learn.keep_former_brief()
    """)
