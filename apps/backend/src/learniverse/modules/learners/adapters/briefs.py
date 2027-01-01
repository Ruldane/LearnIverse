"""Briefs in PostgreSQL. It hides them from children and from other families, so no query here checks it."""

from dataclasses import asdict
from typing import Any
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import Brief, BriefChanged, SavedBrief, Subject

READ = text("""
    SELECT subject, pace, first_help, minutes, until, paused, version,
           learn.counts(until, paused) AS counts, coalesce((
               SELECT jsonb_agg(jsonb_build_object(
                   'pace', former.pace, 'first_help', former.first_help, 'minutes', former.minutes,
                   'replaced_on', (former.replaced_at AT TIME ZONE 'UTC')::date
               ) ORDER BY former.replaced_at DESC)
               FROM learn.former_briefs AS former
               WHERE former.workspace_id = brief.workspace_id AND former.profile_id = brief.profile_id
                 AND former.subject = brief.subject
           ), '[]') AS before
    FROM learn.briefs AS brief WHERE profile_id = :profile_id ORDER BY subject
""")
FIRST = text("""
    INSERT INTO learn.briefs (workspace_id, profile_id, subject, pace, first_help, minutes, until, paused)
    SELECT workspace_id, id, :subject, :pace, :first_help, :minutes, :until, :paused
    FROM learn.profiles WHERE id = :profile_id
    ON CONFLICT DO NOTHING
""")
# PostgreSQL keeps what is replaced: nobody can write a past that did not happen.
NEXT = text("""
    UPDATE learn.briefs
    SET pace = :pace, first_help = :first_help, minutes = :minutes, until = :until, paused = :paused,
        version = uuidv7()
    WHERE profile_id = :profile_id AND subject = :subject AND version = :after
""")
ERASE = text("DELETE FROM learn.briefs WHERE profile_id = :profile_id AND subject = :subject")
SAVED = TypeAdapter(SavedBrief)


class PostgresBriefs:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor, profile_id: UUID) -> list[SavedBrief]:
        async with self._begin(actor) as connection:
            return await _read(connection, profile_id)

    async def write(self, actor: Actor, profile_id: UUID, brief: Brief, after: UUID | None) -> SavedBrief:
        said: dict[str, Any] = asdict(brief)
        async with self._begin(actor) as connection:
            await connection.execute(
                FIRST if after is None else NEXT, {**said, "profile_id": profile_id, "after": after}
            )
            # The same answers are there: just written, sent twice, or chosen by both.
            for now in await _read(connection, profile_id):
                if all(getattr(now, name) == value for name, value in said.items()):
                    return now
        raise BriefChanged

    async def erase(self, actor: Actor, profile_id: UUID, subject: Subject) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(ERASE, {"profile_id": profile_id, "subject": subject})


async def _read(connection: AsyncConnection, profile_id: UUID) -> list[SavedBrief]:
    rows = (await connection.execute(READ, {"profile_id": profile_id})).mappings()
    return [SAVED.validate_python(dict(row)) for row in rows]
