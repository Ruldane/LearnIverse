"""Who each child chose, in PostgreSQL. It hides the rows of others, so no query here needs a condition."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.teachers.adapters.transactions import Begin
from learniverse.modules.teachers.domain import TeacherId

# Both start from the profile of the session: no row for an adult, or for a profile that is out of reach.
CHOSEN = text("""
    SELECT (SELECT teacher FROM learn.chosen_teachers) AS teacher
    FROM learn.profiles WHERE id = iam.acting_profile()
""")
CHOOSE = text("""
    INSERT INTO learn.chosen_teachers (workspace_id, profile_id, teacher)
    SELECT workspace_id, id, :teacher FROM learn.profiles WHERE id = iam.acting_profile()
    ON CONFLICT (workspace_id, profile_id) DO UPDATE SET teacher = excluded.teacher RETURNING teacher
""")


class PostgresChosenTeachers:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor) -> str | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(CHOSEN)).one_or_none()
        if row is None:
            raise NoActiveProfile
        teacher: str | None = row.teacher
        return teacher

    async def choose(self, actor: Actor, teacher: TeacherId) -> None:
        async with self._begin(actor) as connection:
            if (await connection.execute(CHOOSE, {"teacher": teacher})).one_or_none() is None:
                raise NoActiveProfile
