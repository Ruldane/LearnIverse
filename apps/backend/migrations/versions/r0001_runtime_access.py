"""Let the API read the schema revision, and nothing else by default.

`ops` itself is created just before, because it holds the table of revisions.
"""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    # PostgreSQL lets everybody call a new function. Here each right is granted by name.
    op.execute("ALTER DEFAULT PRIVILEGES REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC")
    op.execute("GRANT USAGE ON SCHEMA ops TO learniverse_app")
    op.execute("GRANT SELECT ON ops.alembic_version TO learniverse_app")
