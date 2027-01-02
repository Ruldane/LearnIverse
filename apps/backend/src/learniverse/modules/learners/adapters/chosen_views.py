"""How each child chose to see a lesson, in PostgreSQL. It hides the rows of others, so no query has one."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import View, ViewWish

# Both start from the profile of the session: no row for an adult, or for a profile that is out of reach.
CHOSEN = text("""
    SELECT letters, one_at_a_time, speed
    FROM learn.profiles LEFT JOIN learn.chosen_views ON profile_id = id WHERE id = iam.acting_profile()
""")
CHOOSE = text("""
    INSERT INTO learn.chosen_views AS kept (workspace_id, profile_id, letters, one_at_a_time, speed)
    SELECT workspace_id, id, :letters, :one_at_a_time, coalesce(:speed, 'usual')
    FROM learn.profiles WHERE id = iam.acting_profile()
    ON CONFLICT (workspace_id, profile_id) DO UPDATE SET
        letters = excluded.letters,
        one_at_a_time = excluded.one_at_a_time,
        speed = coalesce(:speed, kept.speed)
    RETURNING letters
""")


class PostgresChosenViews:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor) -> View:
        async with self._begin(actor) as connection:
            row = (await connection.execute(CHOSEN)).one_or_none()
        if row is None:
            raise NoActiveProfile
        return View(row.letters, row.one_at_a_time, row.speed) if row.letters else View()

    async def choose(self, actor: Actor, wish: ViewWish) -> None:
        asked = {"letters": wish.letters, "one_at_a_time": wish.one_at_a_time, "speed": wish.speed}
        async with self._begin(actor) as connection:
            if (await connection.execute(CHOOSE, asked)).one_or_none() is None:
                raise NoActiveProfile
