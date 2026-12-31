"""Briefs in PostgreSQL. It hides them from children and from other families, so no query here checks it."""

from dataclasses import asdict
from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import Brief, BriefChanged, SavedBrief, Subject

READ = text("""
    SELECT subject, pace, first_help, minutes, version FROM learn.briefs
    WHERE profile_id = :profile_id ORDER BY subject
""")
FIRST = text("""
    INSERT INTO learn.briefs (workspace_id, profile_id, subject, pace, first_help, minutes)
    SELECT workspace_id, id, :subject, :pace, :first_help, :minutes FROM learn.profiles WHERE id = :profile_id
    ON CONFLICT DO NOTHING RETURNING version
""")
NEXT = text("""
    UPDATE learn.briefs
    SET pace = :pace, first_help = :first_help, minutes = :minutes, version = uuidv7()
    WHERE profile_id = :profile_id AND subject = :subject AND version = :after RETURNING version
""")
ERASE = text("DELETE FROM learn.briefs WHERE profile_id = :profile_id AND subject = :subject")


class PostgresBriefs:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor, profile_id: UUID) -> list[SavedBrief]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(READ, {"profile_id": profile_id})).mappings()
            return [SavedBrief(**row) for row in rows]

    async def write(self, actor: Actor, profile_id: UUID, brief: Brief, after: UUID | None) -> SavedBrief:
        answers = {**asdict(brief), "profile_id": profile_id}
        async with self._begin(actor) as connection:
            if after is None:
                version = (await connection.execute(FIRST, answers)).scalar_one_or_none()
            else:
                version = (await connection.execute(NEXT, {**answers, "after": after})).scalar_one_or_none()
        if version is not None:
            return SavedBrief(**asdict(brief), version=version)
        for now in await self.of(actor, profile_id):
            # The same answers are there already: sent twice, or chosen by both.
            if now == SavedBrief(**asdict(brief), version=now.version):
                return now
        raise BriefChanged

    async def erase(self, actor: Actor, profile_id: UUID, subject: Subject) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(ERASE, {"profile_id": profile_id, "subject": subject})
