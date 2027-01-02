"""The searches that a family let leave, in PostgreSQL. Only when, never what."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.imports import HERE, ONE_AT_A_TIME, OPENS
from learniverse.modules.ingest.adapters.transactions import Begin
from learniverse.modules.ingest.domain.addresses import TooManyToday
from learniverse.modules.ingest.domain.searches import MOST_SEARCHES_A_DAY, NoSuchSpace, SearchClosed

# Those that no longer count. The rules of the table keep the others.
FORGET = text("DELETE FROM content.web_searches")
TODAY = text("SELECT count(*) FROM content.web_searches")
COUNT = text("INSERT INTO content.web_searches (workspace_id) VALUES (iam.allowed_workspace())")


class PostgresSearchDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def count(self, actor: Actor) -> None:
        async with self._begin(actor) as connection:
            if not (await connection.execute(HERE)).scalar_one():
                raise NoSuchSpace
            await connection.execute(ONE_AT_A_TIME)
            if (await connection.execute(OPENS)).scalar_one() != "searched":
                raise SearchClosed
            await connection.execute(FORGET)
            if (await connection.execute(TODAY)).scalar_one() >= MOST_SEARCHES_A_DAY:
                raise TooManyToday
            await connection.execute(COUNT)
