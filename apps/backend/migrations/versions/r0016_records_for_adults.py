"""An adult of the family reads the lessons of the children, see ADR 0023."""

from alembic import op

revision = "0016"
down_revision = "0015"


def upgrade() -> None:
    # For reading only: a child keeps their own rule, and nobody else writes.
    for table in ("tutor.sessions", "assessment.attempts", "assessment.explanations"):
        op.execute(f"""
            CREATE POLICY read_by_an_adult ON {table} FOR SELECT TO learniverse_app
            USING (workspace_id = (SELECT iam.allowed_workspace())
                   AND (SELECT iam.acting_profile()) IS NULL)
        """)
