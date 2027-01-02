"""A family lets searches leave, apart from addresses, and how many left today. See ADR 0062."""

from alembic import op

revision = "0038"
down_revision = "0037"

# An adult of the family.
ADULT = "(SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL"


def upgrade() -> None:
    _door()
    _searches()


def _door() -> None:
    # A column beside the two states that the release before knows: it still reads them, and when it turns the
    # door, searches are closed.
    op.execute("""
        ALTER TABLE content.web_choices
            ADD COLUMN searches boolean NOT NULL DEFAULT false,
            ADD CONSTRAINT no_search_behind_a_closed_door CHECK (opens = 'given' OR NOT searches)
    """)
    op.execute("GRANT INSERT (searches) ON content.web_choices TO learniverse_app")
    op.execute("""
        CREATE OR REPLACE FUNCTION content.web_opens(space uuid) RETURNS text
        LANGUAGE sql STABLE SET search_path = '' AS $$
            SELECT coalesce((SELECT CASE WHEN searches THEN 'searched' ELSE opens END
                             FROM content.web_choices WHERE workspace_id = $1
                             ORDER BY id DESC LIMIT 1), 'closed')
        $$
    """)


def _searches() -> None:
    # When, and nothing else: what was asked and what was found are kept nowhere.
    op.execute("""
        CREATE TABLE content.web_searches (
            workspace_id uuid NOT NULL REFERENCES iam.workspaces ON DELETE CASCADE,
            id uuid NOT NULL DEFAULT uuidv7(),
            asked_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, id)
        )
    """)
    op.execute("ALTER TABLE content.web_searches ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.web_searches FORCE ROW LEVEL SECURITY")
    op.execute(f"""
        CREATE POLICY adults_only ON content.web_searches TO learniverse_app USING (workspace_id = {ADULT})
    """)
    # Who reached the limit cannot make room before a day.
    op.execute("""
        CREATE POLICY not_before_a_day ON content.web_searches AS RESTRICTIVE FOR DELETE TO learniverse_app
        USING (asked_at < now() - interval '1 day')
    """)
    op.execute("GRANT SELECT, DELETE, INSERT (workspace_id) ON content.web_searches TO learniverse_app")
