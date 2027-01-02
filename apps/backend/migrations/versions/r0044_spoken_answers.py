"""An adult can allow a child to say their answers, see ADR 0072."""

from alembic import op

revision = "0044"
down_revision = "0043"


def upgrade() -> None:
    # Another word, and not a wider meaning of `trying`: who said yes to a sound that stays in the page
    # did not say yes to one that leaves it. Nobody's choice changes here.
    op.execute("""
        ALTER TABLE learn.microphone_choices
            DROP CONSTRAINT microphone_choices_allows_check,
            ADD CONSTRAINT microphone_choices_allows_check
            CHECK (allows IN ('nothing', 'trying', 'answering'))
    """)
