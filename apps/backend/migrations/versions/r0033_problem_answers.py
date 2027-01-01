"""What a child answered to a problem, see ADR 0054."""

from alembic import op

revision = "0033"
down_revision = "0032"

MINE = "workspace_id = (SELECT iam.allowed_workspace()) AND profile_id = (SELECT iam.acting_profile())"


def upgrade() -> None:
    # A number, or a word that the application wrote. Never a text of the child.
    op.execute(r"""
        CREATE TABLE assessment.problem_answers (
            workspace_id uuid NOT NULL,
            profile_id uuid NOT NULL,
            problem text NOT NULL CHECK (problem ~ '^[a-z][a-z_]{0,39}$'),
            run smallint NOT NULL CHECK (run > 0),
            turn smallint NOT NULL CHECK (turn BETWEEN 1 AND 20),
            question text NOT NULL CHECK (question ~ '^[a-z][a-z_]{0,39}$'),
            helped boolean NOT NULL,
            answer text NOT NULL CHECK (answer ~ '^([0-9]{1,6}|[a-z]{1,20})$'),
            observation text NOT NULL CHECK (
                observation IN ('independent_correct', 'assisted_correct', 'incorrect', 'not_observed')
            ),
            by_assistant boolean NOT NULL,
            answered_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (workspace_id, profile_id, problem, run, turn),
            FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
        )
    """)
    op.execute("ALTER TABLE assessment.problem_answers ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE assessment.problem_answers FORCE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY own ON assessment.problem_answers TO learniverse_app USING ({MINE})")
    # Never changed, never erased alone.
    op.execute("GRANT SELECT, INSERT ON assessment.problem_answers TO learniverse_app")
