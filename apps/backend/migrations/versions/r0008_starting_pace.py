"""Where the lesson of a child starts, without showing what an adult said, see ADR 0014."""

from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    # The function runs with the role that owns the tables. That role reads nothing without these two rules.
    # They open the child of the session only, so the function has no condition to forget.
    op.execute("""
        CREATE POLICY starting ON iam.memberships FOR SELECT TO learniverse_owner
        USING (user_id = iam.actor() AND revoked_at IS NULL)
    """)
    op.execute("""
        CREATE POLICY starting ON learn.briefs FOR SELECT TO learniverse_owner
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile()))
    """)
    op.execute("""
        CREATE FUNCTION learn.starting_pace(subject text) RETURNS text
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
            SELECT pace FROM learn.briefs WHERE briefs.subject = $1
        $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION learn.starting_pace(text) TO learniverse_app")
