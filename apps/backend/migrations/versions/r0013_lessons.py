"""The lesson of a child, and each of their answers, see ADR 0019."""

from alembic import op

revision = "0013"
down_revision = "0012"

MINE = "workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile())"


def upgrade() -> None:
    for schema in ("tutor", "assessment"):
        op.execute(f"CREATE SCHEMA {schema}")
        op.execute(f"GRANT USAGE ON SCHEMA {schema} TO learniverse_app")
    # lesson_version: the questions, the path and the evaluator are code. It says which ones.
    op.execute("""
        CREATE TABLE tutor.sessions (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            id uuid NOT NULL DEFAULT uuidv7(),
            lesson text NOT NULL CHECK (lesson ~ '^[a-z][a-z_]{0,39}$'),
            lesson_version smallint NOT NULL CHECK (lesson_version > 0),
            started_at timestamptz NOT NULL DEFAULT now(),
            ended_at timestamptz,
            PRIMARY KEY (workspace_id, profile_id, id),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX one_open_lesson_each ON tutor.sessions (workspace_id, profile_id)
        WHERE ended_at IS NULL
    """)
    # The link holds the child too: an answer cannot join the lesson of a brother or a sister.
    op.execute("""
        CREATE TABLE assessment.attempts (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            session_id uuid NOT NULL,
            turn smallint NOT NULL CHECK (turn BETWEEN 1 AND 20),
            scene text NOT NULL CHECK (scene ~ '^[a-z][a-z_]{0,39}$'),
            first_parts smallint NOT NULL,
            second_parts smallint NOT NULL,
            helped boolean NOT NULL,
            answer text NOT NULL CHECK (answer IN ('first', 'second', 'unsure')),
            observation text NOT NULL CHECK (
                observation IN ('independent_correct', 'assisted_correct', 'incorrect', 'not_observed')
            ),
            by_assistant boolean NOT NULL,
            answered_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, profile_id, session_id, turn),
            FOREIGN KEY (workspace_id, profile_id, session_id) REFERENCES tutor.sessions ON DELETE CASCADE
        )
    """)
    for table in ("tutor.sessions", "assessment.attempts"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY own ON {table} TO learniverse_app USING ({MINE})")
    op.execute("""
        GRANT SELECT, INSERT (workspace_id, profile_id, lesson, lesson_version), UPDATE (ended_at)
        ON tutor.sessions TO learniverse_app
    """)
    # Never changed, never erased alone.
    op.execute("GRANT SELECT, INSERT ON assessment.attempts TO learniverse_app")
