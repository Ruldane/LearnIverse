"""Users and sessions in PostgreSQL. Its clock decides alone when a session ends."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.domain import Refused, SignedIn

ALIVE = "expires_at > now() AND last_seen_at > now() - interval '2 hours'"

PURGE = text(f"DELETE FROM iam.sessions WHERE NOT ({ALIVE})")
REMEMBER = text("INSERT INTO iam.users (issuer, subject) VALUES (:issuer, :subject) ON CONFLICT DO NOTHING")
FIND = text("SELECT id, status FROM iam.users WHERE issuer = :issuer AND subject = :subject")
OPEN = text("""
    INSERT INTO iam.sessions (token_hash, user_id, id_token, expires_at)
    VALUES (:hash, :user_id, :id_token, now() + interval '12 hours')
""")
RECOGNISE = text(f"""
    SELECT user_id, last_seen_at < now() - interval '1 minute' AS stale
    FROM iam.sessions JOIN iam.users ON users.id = user_id
    WHERE token_hash = :hash AND status = 'active' AND {ALIVE}
""")
TOUCH = text("UPDATE iam.sessions SET last_seen_at = now() WHERE token_hash = :hash")
CLOSE = text("DELETE FROM iam.sessions WHERE token_hash = :hash RETURNING id_token")


class PostgresSessions:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def open(self, token_hash: bytes, person: SignedIn, replaces: bytes | None) -> None:
        async with self._transaction() as connection:
            await connection.execute(PURGE)
            if replaces:
                await connection.execute(CLOSE, {"hash": replaces})
            who = {"issuer": person.issuer, "subject": person.subject}
            await connection.execute(REMEMBER, who)
            user_id, status = (await connection.execute(FIND, who)).one()
            if status != "active":
                raise Refused("the account is disabled")
            session = {"hash": token_hash, "user_id": user_id, "id_token": person.id_token}
            await connection.execute(OPEN, session)

    async def user_of(self, token_hash: bytes) -> UUID | None:
        async with self._transaction() as connection:
            session = (await connection.execute(RECOGNISE, {"hash": token_hash})).one_or_none()
            if session is None:
                return None
            # At most one write a minute for each session.
            if session.stale:
                await connection.execute(TOUCH, {"hash": token_hash})
            user_id: UUID = session.user_id
            return user_id

    async def close(self, token_hash: bytes) -> str | None:
        async with self._transaction() as connection:
            return (await connection.execute(CLOSE, {"hash": token_hash})).scalar_one_or_none()

    @asynccontextmanager
    async def _transaction(self) -> AsyncIterator[AsyncConnection]:
        try:
            async with self._engine.begin() as connection:
                yield connection
        except (OperationalError, InterfaceError, PoolTimeout, OSError) as error:
            raise Unavailable(f"database: {type(error).__name__}") from None
