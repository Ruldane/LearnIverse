"""An adult decides about a draft, and the child does the accepted one, see ADR 0047."""

from alembic import op

revision = "0028"
down_revision = "0027"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE content.lesson_drafts
            ADD decision text CHECK (decision IN ('accepted', 'refused')),
            ADD decided_at timestamptz,
            ADD CONSTRAINT decided_once_written CHECK (decision IS NULL OR lesson IS NOT NULL),
            ADD CONSTRAINT decided_on_a_day CHECK (num_nulls(decision, decided_at) IN (0, 2)),
            ADD CONSTRAINT draft_of_a_child UNIQUE (workspace_id, profile_id, id)
    """)
    op.execute("GRANT UPDATE (decision, decided_at) ON content.lesson_drafts TO learniverse_app")
    op.execute("""
        CREATE UNIQUE INDEX one_accepted_lesson ON content.lesson_drafts (workspace_id, profile_id)
        WHERE decision = 'accepted'
    """)
    # For reading only, and until an adult takes it back.
    op.execute("""
        CREATE POLICY accepted_for_the_child ON content.lesson_drafts FOR SELECT TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace())
               AND profile_id = (SELECT iam.acting_profile()) AND decision = 'accepted')
    """)
    # Null is the written lesson. The link holds the child: a lesson never points to a draft of somebody else.
    op.execute("""
        ALTER TABLE tutor.sessions
            ADD draft_id uuid,
            ADD CONSTRAINT draft_of_the_same_child FOREIGN KEY (workspace_id, profile_id, draft_id)
                REFERENCES content.lesson_drafts (workspace_id, profile_id, id)
    """)
    op.execute("CREATE INDEX sessions_draft ON tutor.sessions (workspace_id, profile_id, draft_id)")
    op.execute("GRANT INSERT (draft_id) ON tutor.sessions TO learniverse_app")
