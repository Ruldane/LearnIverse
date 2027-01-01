"""The search in PostgreSQL. The pages of the child are chosen first, then compared. See ADR 0033."""

from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.retrieval.adapters.transactions import Begin
from learniverse.modules.retrieval.domain import Found, FoundPage, NoWords

MOST_PAGES, MOST_LINES = 20, 3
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
