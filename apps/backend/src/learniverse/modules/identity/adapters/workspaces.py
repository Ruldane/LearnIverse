"""The spaces of a person. PostgreSQL hides the others, so no query here needs a condition."""

from uuid import UUID

from sqlalchemy import text

from learniverse.modules.identity.adapters.transactions import Begin
from learniverse.modules.identity.domain import Workspace

OPEN_FAMILY = text("SELECT iam.open_family()")
MINE = text("""
    SELECT id, kind, role FROM iam.workspaces JOIN iam.memberships ON workspace_id = id ORDER BY joined_at, id
""")


class PostgresWorkspaces:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, user_id: UUID) -> list[Workspace]:
        async with self._begin(user_id) as connection:
            return [Workspace(row.id, row.kind, row.role) for row in await connection.execute(MINE)]

    async def open_family(self, user_id: UUID) -> None:
        async with self._begin(user_id) as connection:
            await connection.execute(OPEN_FAMILY)
