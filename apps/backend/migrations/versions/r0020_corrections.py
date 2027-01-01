"""What an adult wrote instead of a line that a program read."""

from alembic import op

revision = "0020"
down_revision = "0019"


def upgrade() -> None:
    # One row for each line that was corrected. The text that the program read stays in `content.readings`.
    # text: null when the line is left out. version: another one at each change.
    op.execute("""
        CREATE TABLE content.corrections (
            workspace_id uuid NOT NULL,
            reading_id uuid NOT NULL,
            page smallint NOT NULL CHECK (page >= 0),
            line smallint NOT NULL CHECK (line >= 0),
            text text CHECK (char_length(text) BETWEEN 1 AND 5000),
            version uuid NOT NULL DEFAULT uuidv7(),
            PRIMARY KEY (workspace_id, reading_id, page, line),
            FOREIGN KEY (workspace_id, reading_id) REFERENCES content.readings ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE content.corrections ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE content.corrections FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY adults_only ON content.corrections TO learniverse_app
        USING (workspace_id = (SELECT iam.allowed_workspace()) AND (SELECT iam.acting_profile()) IS NULL)
    """)
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, reading_id, page, line, text), UPDATE (text, version)
            ON content.corrections TO learniverse_app
    """)
