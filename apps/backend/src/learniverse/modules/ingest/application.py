"""A document is examined, then kept. A worker has it read, or brings it. A search finds where one may be."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import get_args
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.curriculum.public import Grades
from learniverse.modules.ingest.domain.addresses import CannotOpen, Fetched
from learniverse.modules.ingest.domain.documents import LARGEST, Document, Examined, Kind, examine
from learniverse.modules.ingest.domain.readings import CannotRead
from learniverse.modules.ingest.domain.refusals import Refused
from learniverse.modules.ingest.domain.searches import Found, NoSuchQuestion, OurWords, Question, Sort, kept
from learniverse.modules.ingest.domain.sheets import laid_out
from learniverse.modules.ingest.ports import (
    Desk,
    Engine,
    Extractor,
    Fetcher,
    ImportDesk,
    SearchDesk,
    SearchWords,
    Shelf,
)
from learniverse.modules.operations.public import Job, JobRefused


async def receive(shelf: Shelf, actor: Actor, profile_id: UUID, kind: Kind, content: bytes) -> Document:
    """Raise `Refused` or `NoRoom`."""
    # Beside the other requests: reading 50 MB takes a moment.
    examined = await asyncio.to_thread(examine, kind, content)
    return await shelf.add(actor, profile_id, examined)


def reading[Effect](desk: Desk[Effect], extractor: Extractor) -> Callable[[Job], Awaitable[Effect]]:
    """What a worker does for a job that reads a document. Nothing is written before the job is finished."""

    async def work(job: Job) -> Effect:
        gone = JobRefused("document_gone")
        document = await desk.open(job.actor, job.id, job.attempt)
        if document is None:
            raise gone
        try:
            kind, content = document
            if kind == "text/plain":
                # Words already: there is no file to open, and nobody waits behind a book.
                opened = await asyncio.to_thread(laid_out, content)
            else:
                opened = await extractor.read(kind, content)
        except CannotRead as refusal:
            raise JobRefused(refusal.code) from None
        return desk.writing(job.id, opened, gone)

    return work


def importing[Effect](desk: ImportDesk[Effect], fetcher: Fetcher) -> Callable[[Job], Awaitable[Effect]]:
    """What a worker does for a job that opens an address. The door is read just before the address leaves."""

    async def work(job: Job) -> Effect:
        asked = await desk.open(job.actor, job.id, job.attempt)
        if asked is None:
            raise JobRefused("import_gone")
        address, opens = asked
        if opens == "closed":
            raise JobRefused("web_closed")
        try:
            fetched = await fetcher.open(address)
            examined = await asyncio.to_thread(_examined, fetched)
        except (CannotOpen, Refused) as refusal:
            raise JobRefused(refusal.code) from None
        return desk.keeping(job.id, fetched.address, examined, JobRefused)

    return work


def _examined(fetched: Fetched) -> Examined:
    """Like a file that an adult sends."""
    for kind, most in LARGEST.items():
        if fetched.kind == kind:
            if len(fetched.content) > most:
                raise CannotOpen("too_large")
            return examine(kind, fetched.content)
    raise CannotOpen("unknown_type")


class WebSearch:
    """What leaves is chosen by its name in this list. Nothing that a person wrote has a way in."""

    def __init__(
        self, words: SearchWords, grades: Grades, desk: SearchDesk, engine: Engine, seconds: float = 10
    ) -> None:
        self._desk, self._engine, self._seconds = desk, engine, seconds
        self._questions = {one.id: one for one in _questions(words.all(), grades)}

    @property
    def engine(self) -> str:
        return self._engine.name

    @property
    def questions(self) -> list[Question]:
        return list(self._questions.values())

    async def find(self, actor: Actor, question_id: str) -> Found:
        """Once. Raise `NoSuchQuestion`, or what the desk raises, before anything leaves."""
        question = self._questions.get(question_id)
        if question is None:
            raise NoSuchQuestion
        # Counted before it leaves: an answer that got lost may have been paid.
        await self._desk.count(actor)
        try:
            async with asyncio.timeout(self._seconds):
                said = await self._engine.find(question.words, question.language)
        except TimeoutError:
            raise Unavailable("search engine: too slow") from None
        return Found(self._engine.name, question.words, kept(said))


def _questions(ours: OurWords, grades: Grades) -> list[Question]:
    """A class is searched in the language of its school, and only when we have words in it."""
    languages: tuple[Language, ...] = get_args(Language)
    kinds: tuple[Sort, ...] = get_args(Sort)
    made = []
    for skill, said in ours.skills.items():
        for kind in kinds:
            for language in languages:
                words, name = f"{said[language]} {ours.kinds[kind][language]}", f"{skill}.{kind}"
                made.append(Question(f"{name}.{language}", skill, kind, language, None, None, words))
                made += [
                    Question(
                        f"{name}.{one.id}",
                        skill,
                        kind,
                        language,
                        one.name,
                        one.jurisdiction,
                        f"{words} {one.name}",
                    )
                    for one in grades.all()
                    if one.language == language
                ]
    return made
