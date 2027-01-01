"""What children follow, in PostgreSQL. It hides it from children and other families: no query checks it."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import FollowedProgram, ProgramChanged, Subject

READ = text("""
    SELECT subject, follows, said_on, version FROM learn.followed_programs
    WHERE profile_id = :profile_id ORDER BY subject
""")
FIRST = text("""
    INSERT INTO learn.followed_programs (workspace_id, profile_id, subject, follows)
    SELECT workspace_id, id, :subject, :follows FROM learn.profiles WHERE id = :profile_id
    ON CONFLICT DO NOTHING RETURNING subject, follows, said_on, version
""")
NEXT = text("""
    UPDATE learn.followed_programs SET follows = :follows, said_on = DEFAULT, version = DEFAULT
    WHERE profile_id = :profile_id AND subject = :subject AND version = :after
    RETURNING subject, follows, said_on, version
""")
ERASE = text("DELETE FROM learn.followed_programs WHERE profile_id = :profile_id AND subject = :subject")


class PostgresFollowedPrograms:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor, profile_id: UUID) -> list[FollowedProgram]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(READ, {"profile_id": profile_id})).mappings()
            return [FollowedProgram(**row) for row in rows]

    async def write(
        self, actor: Actor, profile_id: UUID, subject: Subject, follows: str, after: UUID | None
    ) -> FollowedProgram:
        said = {"profile_id": profile_id, "subject": subject, "follows": follows}
        async with self._begin(actor) as connection:
            if after is None:
                done = await connection.execute(FIRST, said)
            else:
                done = await connection.execute(NEXT, {**said, "after": after})
            written = done.mappings().one_or_none()
        if written is not None:
            return FollowedProgram(**written)
        for now in await self.of(actor, profile_id):
            # The same answer is there already: sent twice, or chosen by both.
            if (now.subject, now.follows) == (subject, follows):
                return now
        raise ProgramChanged

    async def erase(self, actor: Actor, profile_id: UUID, subject: Subject) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(ERASE, {"profile_id": profile_id, "subject": subject})
