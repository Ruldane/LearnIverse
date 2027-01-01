"""Readings in PostgreSQL, for the people who ask. Like the documents, it hides them by itself."""

from dataclasses import asdict
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.transactions import Begin
from learniverse.modules.ingest.domain.readings import Correction, LineChanged, NoSuchLine, Place, Reading

KIND = "read_document"
# Two adults who ask together ask one after the other. It ends with the transaction.
ONE_AT_A_TIME = text("SELECT pg_advisory_xact_lock(hashtextextended('content.readings ' || :id, 0))")
# A text was written, or the job says where it is. Between two attempts there is no failure yet.
LAST = text("""
    SELECT reading.id, reading.asked_at, reading.pages,
           CASE WHEN reading.pages IS NULL THEN coalesce(job.state, 'failed') ELSE 'completed' END AS state,
           CASE WHEN reading.pages IS NULL AND coalesce(job.state, 'failed') = 'failed'
                THEN coalesce(job.failure, 'worker_lost') END AS failure,
           (SELECT coalesce(jsonb_agg(
                jsonb_build_object('page', page, 'line', line, 'text', text, 'version', version)
                ORDER BY page, line), '[]')
            FROM content.corrections AS correction
            WHERE correction.workspace_id = reading.workspace_id AND correction.reading_id = reading.id
           ) AS corrections
    FROM content.readings AS reading
    JOIN content.documents AS document
        ON document.workspace_id = reading.workspace_id AND document.id = reading.document_id
    LEFT JOIN LATERAL ops.job_state(reading.job_id) AS job ON true
    WHERE document.profile_id = :profile_id AND document.id = :id
    ORDER BY reading.id DESC LIMIT 1
""")
ASK = text("""
    WITH new AS (SELECT uuidv7() AS id)
    INSERT INTO content.readings (workspace_id, id, document_id, job_id)
    SELECT document.workspace_id, new.id, document.id, ops.ask_job(:kind, new.id)
    FROM content.documents AS document, new
    WHERE document.profile_id = :profile_id AND document.id = :id
""")
PICTURE = text("""
    SELECT picture.content FROM content.reading_pictures AS picture
    JOIN content.readings AS reading
        ON reading.workspace_id = picture.workspace_id AND reading.id = picture.reading_id
    JOIN content.documents AS document
        ON document.workspace_id = reading.workspace_id AND document.id = reading.document_id
    WHERE document.profile_id = :profile_id AND document.id = :document_id AND reading.id = :reading_id
      AND picture.page = :page
""")
EXISTS = text("""
    SELECT EXISTS (
        SELECT FROM content.readings AS reading
        JOIN content.documents AS document
            ON document.workspace_id = reading.workspace_id AND document.id = reading.document_id
        WHERE document.profile_id = :profile_id AND document.id = :document_id AND reading.id = :reading_id
          AND reading.pages -> cast(:page AS integer) -> cast(:line AS integer) IS NOT NULL
    )
""")
FIRST = text("""
    INSERT INTO content.corrections (workspace_id, reading_id, page, line, text)
    SELECT workspace_id, id, :page, :line, :words FROM content.readings WHERE id = :reading_id
    ON CONFLICT DO NOTHING RETURNING page, line, text, version
""")
# The second of two waits for the first, then finds another version.
NEXT = text("""
    UPDATE content.corrections SET text = :words, version = uuidv7()
    WHERE reading_id = :reading_id AND page = :page AND line = :line AND version = :after
    RETURNING page, line, text, version
""")
SAME = text("""
    SELECT page, line, text, version FROM content.corrections
    WHERE reading_id = :reading_id AND page = :page AND line = :line AND text IS NOT DISTINCT FROM :words
""")
TOLD = TypeAdapter(Reading)


class PostgresReadings:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def ask(self, actor: Actor, profile_id: UUID, document_id: UUID) -> Reading | None:
        which = {"profile_id": profile_id, "id": document_id}
        async with self._begin(actor) as connection:
            await connection.execute(ONE_AT_A_TIME, {"id": str(document_id)})
            last = await _last(connection, which)
            if last and last.state != "failed":
                return last
            await connection.execute(ASK, {**which, "kind": KIND})
            # Nothing was added when the document is not there, and then nothing is found.
            return await _last(connection, which)

    async def last(self, actor: Actor, profile_id: UUID, document_id: UUID) -> Reading | None:
        async with self._begin(actor) as connection:
            return await _last(connection, {"profile_id": profile_id, "id": document_id})

    async def picture(
        self, actor: Actor, profile_id: UUID, document_id: UUID, reading_id: UUID, page: int
    ) -> bytes | None:
        which = {"profile_id": profile_id, "document_id": document_id, "reading_id": reading_id, "page": page}
        async with self._begin(actor) as connection:
            content: bytes | None = (await connection.execute(PICTURE, which)).scalar_one_or_none()
            return content

    async def correct(
        self, actor: Actor, place: Place, words: str | None, after: UUID | None, /
    ) -> Correction:
        wanted = {**asdict(place), "words": words, "after": after}
        async with self._begin(actor) as connection:
            if not (await connection.execute(EXISTS, wanted)).scalar_one():
                raise NoSuchLine
            for statement in (NEXT if after else FIRST, SAME):
                if row := (await connection.execute(statement, wanted)).mappings().one_or_none():
                    return Correction(**row)
        raise LineChanged


async def _last(connection: AsyncConnection, which: dict[str, UUID]) -> Reading | None:
    row = (await connection.execute(LAST, which)).mappings().one_or_none()
    return TOLD.validate_python(dict(row)) if row else None
