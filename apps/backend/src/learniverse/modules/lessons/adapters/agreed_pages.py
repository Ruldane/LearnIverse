"""The pages that an adult agreed to send, in PostgreSQL. Only the adults of the family find them."""

from typing import Any
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.lessons.adapters.transactions import Begin
from learniverse.modules.lessons.domain import (
    MOST_AGREED,
    MOST_PAGE_BYTES,
    AgreedPage,
    NoRoom,
    NoSuchPage,
    PageChanged,
    PageSeen,
)

# Two adults who agree together do it one after the other, so that they never pass the room together.
ONE_AT_A_TIME = text(
    "SELECT pg_advisory_xact_lock(hashtextextended('content.page_agreements ' || :child, 0))"
)
# The ones that ended by themselves are shown too: an adult then knows why a page no longer leaves.
ALL = text("""
    SELECT yes.id, reading.document_id, yes.reading_id, yes.page, yes.text, yes.agreed_at,
           CASE WHEN yes.text IS DISTINCT FROM search.text_of(yes.workspace_id, yes.reading_id, yes.page)
                THEN 'changed' WHEN yes.recipient <> :recipient THEN 'recipient' END AS ended
    FROM content.page_agreements AS yes
    JOIN content.readings AS reading
        ON reading.workspace_id = yes.workspace_id AND reading.id = yes.reading_id
    WHERE yes.profile_id = :profile_id AND yes.taken_back_at IS NULL
    ORDER BY yes.id
""")
NOW = text("""
    SELECT search.text_of(reading.workspace_id, reading.id, :page) FROM content.readings AS reading
    JOIN content.documents AS document
        ON document.workspace_id = reading.workspace_id AND document.id = reading.document_id
    WHERE document.profile_id = :profile_id AND document.id = :document_id AND reading.id = :reading_id
""")
TAKE_BACK = text("""
    UPDATE content.page_agreements SET taken_back_at = now()
    WHERE profile_id = :profile_id AND id = :id AND taken_back_at IS NULL
""")
AGREE = text("""
    INSERT INTO content.page_agreements (workspace_id, profile_id, reading_id, page, text, recipient)
    VALUES (iam.allowed_workspace(), :profile_id, :reading_id, :page, :text, :recipient)
""")
TOLD = TypeAdapter(list[AgreedPage])


class PostgresAgreedPages:
    def __init__(self, begin: Begin, recipient: str) -> None:
        self._begin, self._recipient = begin, recipient

    async def all(self, actor: Actor, profile_id: UUID) -> list[AgreedPage]:
        async with self._begin(actor) as connection:
            return await self._all(connection, profile_id)

    async def agree(self, actor: Actor, profile_id: UUID, seen: PageSeen) -> list[AgreedPage]:
        said: dict[str, Any] = {"profile_id": profile_id, "recipient": self._recipient, **vars(seen)}
        async with self._begin(actor) as connection:
            await connection.execute(ONE_AT_A_TIME, {"child": str(profile_id)})
            now = (await connection.execute(NOW, said)).scalar_one_or_none()
            if now is None:
                raise NoSuchPage
            if now != seen.text:
                raise PageChanged
            before = await self._all(connection, profile_id)
            same = [one for one in before if (one.reading_id, one.page) == (seen.reading_id, seen.page)]
            if same and same[0].ended is None:
                return before
            others = [len(one.text.encode()) for one in before if one not in same]
            if len(others) >= MOST_AGREED or sum(others) + len(seen.text.encode()) > MOST_PAGE_BYTES:
                raise NoRoom
            for one in same:
                await connection.execute(TAKE_BACK, {"profile_id": profile_id, "id": one.id})
            await connection.execute(AGREE, said)
            return await self._all(connection, profile_id)

    async def take_back(self, actor: Actor, profile_id: UUID, agreement: UUID) -> list[AgreedPage]:
        async with self._begin(actor) as connection:
            await connection.execute(TAKE_BACK, {"profile_id": profile_id, "id": agreement})
            return await self._all(connection, profile_id)

    async def _all(self, connection: AsyncConnection, profile_id: UUID) -> list[AgreedPage]:
        asked = {"profile_id": profile_id, "recipient": self._recipient}
        rows = (await connection.execute(ALL, asked)).mappings().all()
        return TOLD.validate_python([dict(row) for row in rows])
