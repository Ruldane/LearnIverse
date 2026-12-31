"""Files kept in PostgreSQL for a day. It hides from a child what is for adults, see ADR 0026."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.exports.adapters.transactions import Begin

FIND = text("""
    SELECT content FROM exports.files WHERE digest = :digest AND made_at > now() - interval '1 day'
""")
FORGET = text("DELETE FROM exports.files WHERE made_at <= now() - interval '1 day'")
KEEP = text("""
    INSERT INTO exports.files (digest, adults_only, content) VALUES (:digest, :adults_only, :content)
    ON CONFLICT DO NOTHING
""")


class PostgresFiles:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def find(self, actor: Actor, digest: str) -> bytes | None:
        async with self._begin(actor) as connection:
            content: bytes | None = (await connection.execute(FIND, {"digest": digest})).scalar_one_or_none()
        return content

    async def keep(self, actor: Actor, digest: str, content: bytes, *, adults_only: bool) -> None:
        file = {"digest": digest, "adults_only": adults_only, "content": content}
        async with self._begin(actor) as connection:
            await connection.execute(FORGET)
            await connection.execute(KEEP, file)
