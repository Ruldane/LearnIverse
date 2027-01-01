"""An adult of the family reads what a child answered to a problem, see ADR 0055."""

from alembic import op

revision = "0034"
down_revision = "0033"


def upgrade() -> None:
    # For reading only: a child keeps their own rule, and nobody else writes.
    op.execute("""
        CREATE POLICY read_by_an_adult ON assessment.problem_answers FOR SELECT TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace())
               AND (SELECT iam.acting_profile()) IS NULL)
    """)
