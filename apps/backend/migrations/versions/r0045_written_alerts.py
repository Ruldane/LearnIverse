"""Code can raise the alert of a child who wrote that they are in danger, see ADR 0074."""

from alembic import op

revision = "0045"
down_revision = "0044"


def upgrade() -> None:
    # `written` says how the alert came. What the child wrote is kept nowhere.
    op.execute("""
        ALTER TABLE ops.alerts
            DROP CONSTRAINT alerts_reason_check,
            ADD CONSTRAINT alerts_reason_check
            CHECK (reason IN ('hurt', 'very_bad', 'something_else', 'written'))
    """)
