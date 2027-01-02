"""Where each child chose to work, in PostgreSQL. It hides the rows of others, so no query has one."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import World

# Both start from the profile of the session: no row for an adult, or for a profile that is out of reach.
CHOSEN = text("""
    SELECT (SELECT world FROM learn.chosen_worlds) AS world
    FROM learn.profiles WHERE id = iam.acting_profile()
""")
CHOOSE = text("""
    INSERT INTO learn.chosen_worlds (workspace_id, profile_id, world)
    SELECT workspace_id, id, :world FROM learn.profiles WHERE id = iam.acting_profile()
    ON CONFLICT (workspace_id, profile_id) DO UPDATE SET world = excluded.world RETURNING world
""")


class PostgresChosenWorlds:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor) -> str | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(CHOSEN)).one_or_none()
        if row is None:
            raise NoActiveProfile
        world: str | None = row.world
        return world

    async def choose(self, actor: Actor, world: World) -> None:
        async with self._begin(actor) as connection:
            if (await connection.execute(CHOOSE, {"world": world})).one_or_none() is None:
                raise NoActiveProfile
