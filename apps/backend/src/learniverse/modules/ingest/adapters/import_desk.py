"""What the role of the worker reaches here: two functions, and only for the job that it holds."""

from collections.abc import Awaitable, Callable
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.transactions import Begin
from learniverse.modules.ingest.domain.addresses import Opens
from learniverse.modules.ingest.domain.documents import FAMILY_BYTES, FAMILY_DOCUMENTS, Examined

KIND = "open_address"
OPEN = text("SELECT address, opens FROM content.open_import(:job, :attempt)")
KEEP = text("""
    SELECT content.keep_import(:job, :address, :digest, :kind, :width, :height, :content, :bytes, :documents)
""")


class PostgresImportDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, actor: Actor, job_id: UUID, attempt: int) -> tuple[str, Opens] | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(OPEN, {"job": job_id, "attempt": attempt})).one_or_none()
            return (row.address, row.opens) if row else None

    def keeping(
        self, job_id: UUID, address: str, examined: Examined, refused: Callable[[str], Exception]
    ) -> Callable[[AsyncConnection], Awaitable[None]]:
        most = {"bytes": FAMILY_BYTES, "documents": FAMILY_DOCUMENTS}
        told = {**vars(examined), **most, "job": job_id, "address": address}

        async def write(connection: AsyncConnection) -> None:
            said = (await connection.execute(KEEP, told)).scalar_one()
            if said != "kept":
                # The transaction is undone: the job is not completed either.
                raise refused(said)

        return write
