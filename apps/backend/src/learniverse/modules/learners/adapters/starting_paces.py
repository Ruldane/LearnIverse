"""Where a child starts, from PostgreSQL. A session of a child cannot read the briefs themselves."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import Pace, Subject

# No row for an adult, or for a profile that is out of reach.
START = text("""
    SELECT learn.starting_pace(:subject) AS pace FROM learn.profiles WHERE id = iam.acting_profile()
""")


class PostgresStartingPaces:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor, subject: Subject) -> Pace | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(START, {"subject": subject})).one_or_none()
        if row is None:
            raise NoActiveProfile
        pace: Pace | None = row.pace
        return pace
