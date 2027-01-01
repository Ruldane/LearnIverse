"""The search in PostgreSQL. The pages of the child are chosen first, then compared. See ADR 0033 and 0035."""

import json
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.retrieval.adapters.transactions import Begin
from learniverse.modules.retrieval.domain import Close, Found, FoundPage, Meaning, NoWords

MOST_PAGES, MOST_LINES = 20, 3
# A page that is only close is read by a person: three of them, not twenty.
MOST_CLOSE, MOST_CLOSE_LINES = 3, 5
BEFORE = text("""
    SELECT search.asked(:words, true) IS NULL AS nothing, (
        SELECT count(*) FROM content.documents AS document
        WHERE document.profile_id = :profile_id AND NOT EXISTS (
            SELECT FROM content.readings AS reading
            WHERE reading.workspace_id = document.workspace_id AND reading.document_id = document.id
              AND reading.pages IS NOT NULL
        )
    ) AS unread
""")
# When a line holds every word, the lines that hold only some of them say nothing more.
FIND = text("""
    WITH asked AS MATERIALIZED (
        SELECT search.asked(:words, true) AS all_of_them, search.asked(:words, false) AS one_of_them
    ), best AS (
        SELECT page.workspace_id, page.reading_id, page.page, reading.document_id, all_of_them, one_of_them,
               row_number() OVER (
                   ORDER BY ts_rank(page.words, all_of_them) DESC, reading.document_id DESC, page.page
               ) AS place
        FROM asked, content.documents AS document
        JOIN content.readings AS reading
            ON reading.workspace_id = document.workspace_id AND reading.document_id = document.id
        JOIN search.pages AS page
            ON page.workspace_id = reading.workspace_id AND page.reading_id = reading.id
        WHERE document.profile_id = :profile_id AND page.words @@ all_of_them
        ORDER BY place LIMIT :most_pages
    )
    SELECT document_id, page, (
        SELECT coalesce(jsonb_agg(jsonb_build_object('line', line, 'text', text) ORDER BY line), '[]')
        FROM (
            SELECT line, text FROM (
                SELECT line, text, words, bool_or(words @@ all_of_them) OVER () AS whole
                FROM search.lines_of(workspace_id, reading_id, page), search.words_of(text) AS words
            ) AS lines
            WHERE words @@ CASE WHEN whole THEN all_of_them ELSE one_of_them END
            ORDER BY ts_rank(words, one_of_them) DESC, line LIMIT :most_lines
        ) AS shown
    ) AS lines
    FROM best ORDER BY place
""")
ASK = text("SELECT search.ask_meaning(:profile_id, :space)")
WAITING = text("""
    SELECT count(*) FROM content.documents AS document
    JOIN content.readings AS reading
        ON reading.workspace_id = document.workspace_id AND reading.document_id = document.id
    JOIN search.pages AS page ON page.workspace_id = reading.workspace_id AND page.reading_id = reading.id
    WHERE document.profile_id = :profile_id AND page.space IS DISTINCT FROM :space
""")
# Each page once, by its closest passage.
CLOSE = text("""
    WITH asked AS MATERIALIZED (
        SELECT search.asked(:words, true) AS all_of_them, cast(:vector AS public.vector) AS meaning
    ), closest AS (
        SELECT DISTINCT ON (page.reading_id, page.page)
               page.workspace_id, page.reading_id, page.page, reading.document_id,
               passage.first_line, passage.last_line, passage.meaning <=> asked.meaning AS distance
        FROM asked, content.documents AS document
        JOIN content.readings AS reading
            ON reading.workspace_id = document.workspace_id AND reading.document_id = document.id
        JOIN search.pages AS page
            ON page.workspace_id = reading.workspace_id AND page.reading_id = reading.id
        JOIN search.passages AS passage
            ON passage.workspace_id = page.workspace_id AND passage.reading_id = page.reading_id
            AND passage.page = page.page
        WHERE document.profile_id = :profile_id AND page.space = :space AND NOT page.words @@ all_of_them
        ORDER BY page.reading_id, page.page, distance, passage.number
    )
    SELECT document_id, page, (
        SELECT coalesce(jsonb_agg(jsonb_build_object('line', line, 'text', text) ORDER BY line), '[]')
        FROM (
            SELECT line, text FROM search.lines_of(workspace_id, reading_id, page)
            WHERE line BETWEEN first_line AND last_line ORDER BY line LIMIT :most_lines
        ) AS shown
    ) AS lines
    FROM (
        SELECT * FROM closest ORDER BY distance, document_id DESC, page LIMIT :most_pages
    ) AS best ORDER BY distance, document_id DESC, page
""")
TOLD = TypeAdapter(list[FoundPage])


class PostgresSearch:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def pages(self, actor: Actor, profile_id: UUID, words: str) -> Found:
        asked = {"profile_id": profile_id, "words": words}
        # One more than what is shown says that there are others.
        most = {"most_pages": MOST_PAGES + 1, "most_lines": MOST_LINES}
        async with self._begin(actor) as connection:
            before = (await connection.execute(BEFORE, asked)).one()
            if before.nothing:
                raise NoWords
            rows = (await connection.execute(FIND, {**asked, **most})).mappings().all()
        found = TOLD.validate_python([dict(row) for row in rows])
        return Found(found[:MOST_PAGES], more=len(found) > MOST_PAGES, unread=before.unread)

    async def close(self, actor: Actor, profile_id: UUID, words: str, meaning: Meaning) -> Close:
        asked = {"profile_id": profile_id, "space": meaning.space}
        what = {"words": words, "vector": json.dumps(meaning.vector)}
        most = {"most_pages": MOST_CLOSE, "most_lines": MOST_CLOSE_LINES}
        async with self._begin(actor) as connection:
            not_yet = (await connection.execute(WAITING, asked)).scalar_one()
            if not_yet:
                await connection.execute(ASK, asked)
            rows = (await connection.execute(CLOSE, {**asked, **what, **most})).mappings().all()
        return Close(TOLD.validate_python([dict(row) for row in rows]), not_yet)
