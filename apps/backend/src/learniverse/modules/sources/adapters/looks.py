"""What was seen of each source, in PostgreSQL. The API reads it, the worker writes it with two functions."""

from collections.abc import Sequence
from datetime import UTC

from sqlalchemy import text

from learniverse.modules.sources.adapters.transactions import Begin
from learniverse.modules.sources.domain import Look

READ = text("SELECT source_id, looked_at, sha256 FROM sources.looks WHERE looked_at IS NOT NULL")
NEXT = text("SELECT sources.next_look(:ids)")
KEEP = text("SELECT sources.keep_look(:id, :sha256)")


class PostgresLooks:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def all(self) -> dict[str, Look]:
        async with self._begin() as connection:
            rows = await connection.execute(READ)
        return {row.source_id: Look(row.looked_at.astimezone(UTC).date(), row.sha256) for row in rows}


class PostgresLookDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def next(self, ids: Sequence[str]) -> str | None:
        async with self._begin() as connection:
            id: str | None = (await connection.execute(NEXT, {"ids": list(ids)})).scalar_one()
        return id

    async def keep(self, id: str, sha256: str | None) -> None:
        async with self._begin() as connection:
            await connection.execute(KEEP, {"id": id, "sha256": sha256})
