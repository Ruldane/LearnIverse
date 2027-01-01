"""Documents in PostgreSQL. It hides them from children and from other families, so no query checks it."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.transactions import Begin
from learniverse.modules.ingest.domain.documents import (
    FAMILY_BYTES,
    FAMILY_DOCUMENTS,
    Document,
    Examined,
    Kind,
    NoRoom,
)

SEEN = "id, kind, size, width, height, added_at"
# Two documents of one family are counted one after the other. It ends with the transaction.
ONE_AT_A_TIME = text("""
    SELECT pg_advisory_xact_lock(hashtextextended('content.documents ' || iam.allowed_workspace(), 0))
""")
SAME = text(f"SELECT {SEEN} FROM content.documents WHERE profile_id = :profile_id AND digest = :digest")
KEPT = text("SELECT count(*) AS documents, coalesce(sum(size), 0) AS bytes FROM content.documents")
ADD = text(f"""
    INSERT INTO content.documents (workspace_id, profile_id, digest, kind, width, height, content)
    SELECT workspace_id, id, :digest, :kind, :width, :height, :content
    FROM learn.profiles WHERE id = :profile_id RETURNING {SEEN}
""")
OF = text(
    f"SELECT {SEEN} FROM content.documents WHERE profile_id = :profile_id ORDER BY added_at DESC, id DESC"
)
CONTENT = text("SELECT kind, content FROM content.documents WHERE profile_id = :profile_id AND id = :id")
ERASE = text("DELETE FROM content.documents WHERE profile_id = :profile_id AND id = :id")


class PostgresShelf:
    def __init__(
        self, begin: Begin, most_bytes: int = FAMILY_BYTES, most_documents: int = FAMILY_DOCUMENTS
    ) -> None:
        self._begin = begin
        self._most_bytes, self._most_documents = most_bytes, most_documents

    async def add(self, actor: Actor, profile_id: UUID, examined: Examined) -> Document:
        values = {**vars(examined), "profile_id": profile_id}
        async with self._begin(actor) as connection:
            await connection.execute(ONE_AT_A_TIME)
            same = {"profile_id": profile_id, "digest": examined.digest}
            row = (await connection.execute(SAME, same)).mappings().one_or_none()
            if row is None:
                kept = (await connection.execute(KEPT)).one()
                if kept.documents >= self._most_documents:
                    raise NoRoom
                if kept.bytes + len(examined.content) > self._most_bytes:
                    raise NoRoom
                row = (await connection.execute(ADD, values)).mappings().one()
            return Document(**row)

    async def of(self, actor: Actor, profile_id: UUID) -> list[Document]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(OF, {"profile_id": profile_id})).mappings()
            return [Document(**row) for row in rows]

    async def content(self, actor: Actor, profile_id: UUID, document_id: UUID) -> tuple[Kind, bytes] | None:
        async with self._begin(actor) as connection:
            which = {"profile_id": profile_id, "id": document_id}
            row = (await connection.execute(CONTENT, which)).one_or_none()
            return (row.kind, row.content) if row else None

    async def erase(self, actor: Actor, profile_id: UUID, document_id: UUID) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(ERASE, {"profile_id": profile_id, "id": document_id})
