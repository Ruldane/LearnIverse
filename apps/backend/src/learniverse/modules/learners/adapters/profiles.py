"""Profiles in PostgreSQL. It hides what the actor cannot see, so no query here needs a condition."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import AliasTaken, NoSuchSpace, Profile

VISIBLE = text("SELECT id, alias FROM learn.profiles ORDER BY created_at, id")
WHERE = text("SELECT iam.allowed_workspace()")
ADD = text("""
    INSERT INTO learn.profiles (workspace_id, alias) VALUES (:workspace_id, :alias)
    ON CONFLICT (workspace_id, lower(alias)) DO NOTHING RETURNING id, alias
""")


class PostgresProfiles:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor) -> list[Profile]:
        async with self._begin(actor) as connection:
            return [Profile(row.id, row.alias) for row in await connection.execute(VISIBLE)]

    async def add(self, actor: Actor, alias: str) -> Profile:
        async with self._begin(actor) as connection:
            workspace_id = (await connection.execute(WHERE)).scalar_one()
            if workspace_id is None:
                raise NoSuchSpace
            place = {"workspace_id": workspace_id, "alias": alias}
            added = (await connection.execute(ADD, place)).one_or_none()
            if added is None:
                raise AliasTaken
            return Profile(added.id, added.alias)
