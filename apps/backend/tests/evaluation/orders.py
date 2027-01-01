"""Every order of the pages of one child, to compare with the one that the search has."""

import asyncio
import json

from sqlalchemy import Connection, text

from learniverse.modules.retrieval.public import Encoder

# What a person sees at once, of the pages that hold the words and of those that are only close.
SHOWN = 3
WORDS, MEANING = "words alone", "meaning alone"
TODAY, FUSION = "words, then meaning", "words, then both in one"
NOTES = text("""
    SELECT page.page,
           CASE WHEN page.words @@ search.asked(:words, true)
                THEN ts_rank(page.words, search.asked(:words, true)) END AS whole,
           CASE WHEN page.words @@ search.asked(:words, false)
                THEN ts_rank(page.words, search.asked(:words, false)) END AS some,
           min(passage.meaning <=> cast(:vector AS public.vector)) AS distance
    FROM search.pages AS page
    JOIN content.readings AS reading ON reading.id = page.reading_id
    JOIN search.passages AS passage ON passage.reading_id = page.reading_id AND passage.page = page.page
    WHERE reading.document_id = :document
    GROUP BY page.page, page.words
""")

WHOSE = text("""
    SELECT reading.document_id FROM search.passages AS passage
    JOIN content.readings AS reading ON reading.id = passage.reading_id
    ORDER BY passage.meaning <=> cast(:vector AS public.vector) LIMIT :shown
""")


def whose(connection: Connection, encoder: Encoder, words: str) -> set[str]:
    """Who has the closest pages of the whole base. The search never looks at it like this."""
    vector = json.dumps(asyncio.run(encoder.question(words)).vector)
    return {str(owner) for owner in connection.execute(WHOSE, {"vector": vector, "shown": SHOWN}).scalars()}


def fuse(*orders: list[int], constant: int = 60) -> list[int]:
    notes: dict[int, float] = {}
    for order in orders:
        for place, page in enumerate(order, start=1):
            notes[page] = notes.get(page, 0) + 1 / (constant + place)
    return sorted(notes, key=lambda page: (-notes[page], page))


def _by_words(notes: list[tuple[int, float | None]]) -> list[int]:
    return [page for note, page in sorted((-note, page) for page, note in notes if note is not None)]


def orders(connection: Connection, encoder: Encoder, document: str, words: str) -> dict[str, list[int]]:
    """The pages that a person would see, the first one first."""
    vector = json.dumps(asyncio.run(encoder.question(words)).vector)
    pages = connection.execute(NOTES, {"document": document, "words": words, "vector": vector}).all()
    near = [page.page for page in sorted(pages, key=lambda page: (page.distance, page.page))]
    some = _by_words([(page.page, page.some) for page in pages])
    whole = _by_words([(page.page, page.whole) for page in pages])
    first = whole[:SHOWN]

    def after(order: list[int]) -> list[int]:
        return first + [page for page in order if page not in whole][:SHOWN]

    return {
        WORDS: first,
        MEANING: near[:SHOWN],
        TODAY: after(near),
        FUSION: after(fuse(near, some)),
    }
