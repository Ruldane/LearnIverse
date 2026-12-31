"""Users and sessions in PostgreSQL. Its clock decides alone when a session ends."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.identity.adapters.transactions import Begin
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
    SELECT user_id, workspace_id, profile_id, last_seen_at < now() - interval '1 minute' AS stale
    FROM iam.sessions JOIN iam.users ON users.id = user_id
    WHERE token_hash = :hash AND status = 'active' AND {ALIVE}
""")
TOUCH = text("UPDATE iam.sessions SET last_seen_at = now() WHERE token_hash = :hash")
# One statement: of two profiles opened at once, one only finds the session of the adult.
ENTER = text(f"""
    WITH adult AS (
        DELETE FROM iam.sessions WHERE token_hash = :old AND profile_id IS NULL AND {ALIVE}
        RETURNING user_id, id_token, expires_at
    )
    INSERT INTO iam.sessions (token_hash, user_id, id_token, expires_at, workspace_id, profile_id)
    SELECT :new, user_id, id_token, expires_at, :workspace_id, :profile_id FROM adult
    RETURNING true
""")
CLOSE = text("DELETE FROM iam.sessions WHERE token_hash = :hash RETURNING id_token")


class PostgresSessions:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, token_hash: bytes, person: SignedIn, replaces: bytes | None) -> None:
        async with self._begin() as connection:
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

    async def enter(self, token_hash: bytes, new_hash: bytes, workspace_id: UUID, profile_id: UUID) -> bool:
        place = {"old": token_hash, "new": new_hash, "workspace_id": workspace_id, "profile_id": profile_id}
        async with self._begin() as connection:
            return (await connection.execute(ENTER, place)).scalar_one_or_none() is not None

    async def actor_of(self, token_hash: bytes) -> Actor | None:
        async with self._begin() as connection:
            session = (await connection.execute(RECOGNISE, {"hash": token_hash})).one_or_none()
            if session is None:
                return None
            # At most one write a minute for each session.
            if session.stale:
                await connection.execute(TOUCH, {"hash": token_hash})
            return Actor(session.user_id, session.workspace_id, session.profile_id)

    async def close(self, token_hash: bytes) -> str | None:
        async with self._begin() as connection:
            return (await connection.execute(CLOSE, {"hash": token_hash})).scalar_one_or_none()
