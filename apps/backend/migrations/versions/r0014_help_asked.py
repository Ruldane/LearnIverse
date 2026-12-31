"""The question for which a child asked for help before answering, see ADR 0020."""

from alembic import op

revision = "0014"
down_revision = "0013"


def upgrade() -> None:
    # Nullable, and the previous release never reads it.
    op.execute("ALTER TABLE tutor.sessions ADD COLUMN help_turn smallint CHECK (help_turn BETWEEN 1 AND 20)")
    op.execute("GRANT UPDATE (help_turn) ON tutor.sessions TO learniverse_app")
