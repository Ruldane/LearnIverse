"""The door of a family and the addresses that it gave, in PostgreSQL, which hides them by itself."""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.import_desk import KIND
from learniverse.modules.ingest.adapters.transactions import Begin
from learniverse.modules.ingest.domain.addresses import (
    MOST_A_DAY,
    Door,
    Import,
    Opens,
    TooManyToday,
    WebChange,
    WebClosed,
)

# Two requests of one family come one after the other. It ends with the transaction.
ONE_AT_A_TIME = text("""
    SELECT pg_advisory_xact_lock(hashtextextended('content.imports ' || iam.allowed_workspace(), 0))
""")
HERE = text("SELECT iam.allowed_workspace() IS NOT NULL AND iam.acting_profile() IS NULL")
CHOOSE = text("""
    INSERT INTO content.web_choices (workspace_id, opens, searches)
    SELECT space, CASE :opens WHEN 'searched' THEN 'given' ELSE :opens END, :opens = 'searched'
    FROM iam.allowed_workspace() AS space WHERE content.web_opens(space) <> :opens
""")
# Who changes their mind a hundred times reads the last twenty.
CHANGES = text("""
    SELECT CASE WHEN searches THEN 'searched' ELSE opens END AS opens,
           chosen_by IS NOT DISTINCT FROM iam.actor() AS by_me, chosen_at AS at
    FROM content.web_choices ORDER BY id DESC LIMIT 20
""")
OPENS = text("SELECT content.web_opens(iam.allowed_workspace())")
SEEN = """
    SELECT import.id, import.address, import.asked_at, import.document_id, import.opened_address,
           import.opened_at,
           CASE WHEN import.document_id IS NULL THEN coalesce(job.state, 'failed') ELSE 'completed' END
               AS state,
           CASE WHEN import.document_id IS NULL AND coalesce(job.state, 'failed') = 'failed'
                THEN coalesce(job.failure, 'worker_lost') END AS failure
    FROM content.imports AS import LEFT JOIN LATERAL ops.job_state(import.job_id) AS job ON true
    WHERE import.profile_id = :profile_id
"""
OF = text(f"{SEEN} ORDER BY import.id DESC")
ONE = text(f"{SEEN} AND import.id = :id")
WAITING = text(f"{SEEN} AND import.address = :address AND job.state IN ('queued', 'running')")
TODAY = text("SELECT count(*) FROM content.imports WHERE asked_at > now() - interval '1 day'")
ASK = text("""
    WITH new AS (SELECT uuidv7() AS id)
    INSERT INTO content.imports (workspace_id, id, profile_id, address, job_id)
    SELECT child.workspace_id, new.id, child.id, :address, ops.ask_job(:kind, new.id)
    FROM learn.profiles AS child, new WHERE child.id = :profile_id RETURNING id
""")
FORGET = text("DELETE FROM content.imports WHERE profile_id = :profile_id AND id = :id")


class PostgresDoors:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor) -> Door | None:
        async with self._begin(actor) as connection:
            return await _door(connection)

    async def choose(self, actor: Actor, opens: Opens) -> Door | None:
        async with self._begin(actor) as connection:
            if not (await connection.execute(HERE)).scalar_one():
                return None
            await connection.execute(ONE_AT_A_TIME)
            await connection.execute(CHOOSE, {"opens": opens})
            return await _door(connection)


class PostgresImports:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def ask(self, actor: Actor, profile_id: UUID, address: str) -> Import:
        which = {"profile_id": profile_id, "address": address}
        async with self._begin(actor) as connection:
            await connection.execute(ONE_AT_A_TIME)
            if (await connection.execute(OPENS)).scalar_one() == "closed":
                raise WebClosed
            if row := (await connection.execute(WAITING, which)).mappings().one_or_none():
                return Import(**row)
            if (await connection.execute(TODAY)).scalar_one() >= MOST_A_DAY:
                raise TooManyToday
            new = (await connection.execute(ASK, {**which, "kind": KIND})).scalar_one()
            row = (await connection.execute(ONE, {"profile_id": profile_id, "id": new})).mappings().one()
            return Import(**row)

    async def of(self, actor: Actor, profile_id: UUID) -> list[Import]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(OF, {"profile_id": profile_id})).mappings()
            return [Import(**row) for row in rows]

    async def forget(self, actor: Actor, profile_id: UUID, import_id: UUID) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(FORGET, {"profile_id": profile_id, "id": import_id})


async def _door(connection: AsyncConnection) -> Door | None:
    if not (await connection.execute(HERE)).scalar_one():
        return None
    changes = [WebChange(**row) for row in (await connection.execute(CHANGES)).mappings()]
    return Door(changes[0].opens if changes else "closed", changes)
