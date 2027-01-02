"""How fast a child wants a lesson to be read aloud, see ADR 0069."""

from alembic import op

revision = "0042"
down_revision = "0041"


def upgrade() -> None:
    # The previous release writes a row without it.
    op.execute("""
        ALTER TABLE learn.chosen_views
        ADD COLUMN speed text NOT NULL DEFAULT 'usual' CHECK (speed IN ('slow', 'usual', 'quick'))
    """)
    op.execute("GRANT INSERT (speed), UPDATE (speed) ON learn.chosen_views TO learniverse_app")
