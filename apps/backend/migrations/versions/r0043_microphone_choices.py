"""What an adult allows a child to do with the microphone, see ADR 0071."""

from alembic import op

revision = "0043"
down_revision = "0042"


def upgrade() -> None:
    # Never changed or erased by somebody: the last line is what is allowed, the others say who and when.
    op.execute("""
        CREATE TABLE learn.microphone_choices (
            workspace_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT uuidv7(),
            profile_id uuid NOT NULL,
            allows text NOT NULL CHECK (allows IN ('nothing', 'trying')),
            chosen_by uuid DEFAULT iam.actor() REFERENCES iam.users ON DELETE SET NULL,
            chosen_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("""
        CREATE INDEX microphone_choices_profile
        ON learn.microphone_choices (workspace_id, profile_id, id DESC)
    """)
    op.execute("CREATE INDEX microphone_choices_user ON learn.microphone_choices (chosen_by)")
    op.execute("ALTER TABLE learn.microphone_choices ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE learn.microphone_choices FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY adults_only ON learn.microphone_choices TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL)
    """)
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, profile_id, allows) ON learn.microphone_choices TO learniverse_app
    """)
    # The function runs with the role that owns the table. This rule opens the child of the session only,
    # so the function has no condition to forget.
    op.execute("""
        CREATE POLICY allowing ON learn.microphone_choices FOR SELECT TO learniverse_owner
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile()))
    """)
    # Not who chose, nor when: a child only learns what they can do.
    op.execute("""
        CREATE FUNCTION learn.microphone_allows() RETURNS text
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT coalesce((SELECT allows FROM learn.microphone_choices ORDER BY id DESC LIMIT 1), 'nothing')
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION learn.microphone_allows() TO learniverse_app")
