"""A change and its receipt, in one transaction. PostgreSQL hides the receipts of others, see ADR 0017."""

from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile, RequestReused

FORGET = text("DELETE FROM ops.receipts WHERE created_at < now() - interval '1 day'")
# Waits while another transaction holds the same key. No row for an adult, or for a profile out of reach.
OPEN = text("""
    INSERT INTO ops.receipts (workspace_id, profile_id, user_id, action, request_id, asked)
    SELECT workspace_id, id, iam.actor(), :action, :request_id, :asked
    FROM learn.profiles WHERE id = iam.acting_profile()
    ON CONFLICT DO NOTHING RETURNING request_id
""")
KEPT = text("""
    SELECT asked, result::text AS result FROM ops.receipts WHERE action = :action AND request_id = :request_id
""")
KEEP = text("""
    UPDATE ops.receipts SET result = CAST(:result AS jsonb)
    WHERE action = :action AND request_id = :request_id
""")


class Transactions(Protocol):
    def together(self, actor: Actor, /) -> AbstractAsyncContextManager[AsyncConnection]:
        """Everything opened for this person until the end joins this one transaction."""
        ...


class PostgresReceipts:
    def __init__(self, transactions: Transactions) -> None:
        self._transactions = transactions

    async def once(
        self, actor: Actor, action: str, request_id: UUID, asked: str, act: Callable[[], Awaitable[str]]
    ) -> str:
        key = {"action": action, "request_id": request_id}
        async with self._transactions.together(actor) as connection:
            await connection.execute(FORGET)
            opened = await connection.execute(OPEN, key | {"asked": asked})
            if opened.one_or_none():
                result = await act()
                await connection.execute(KEEP, key | {"result": result})
                return result
            kept = (await connection.execute(KEPT, key)).one_or_none()
        if kept is None:
            raise NoActiveProfile
        if kept.asked != asked:
            raise RequestReused
        answer: str = kept.result
        return answer
