"""The process that does the long work that somebody asked for. Its role reads no table, see ADR 0028."""

import asyncio
import logging
import os
import signal

from sqlalchemy.ext.asyncio import AsyncEngine

from learniverse.adapters.postgres.connection import async_engine, database_url
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.modules.ingest.adapters.desk import PostgresDesk as Documents
from learniverse.modules.ingest.adapters.extractor import HttpExtractor
from learniverse.modules.ingest.adapters.readings import KIND
from learniverse.modules.ingest.public import Extractor, reading
from learniverse.modules.operations.adapters.jobs import Effect, PostgresJobs
from learniverse.modules.operations.public import Worker
from learniverse.modules.retrieval.adapters.desk import KIND as MEANING
from learniverse.modules.retrieval.adapters.desk import PostgresDesk as Pages
from learniverse.modules.retrieval.adapters.encoder import HttpEncoder
from learniverse.modules.retrieval.public import Encoder, understanding


def create_worker(engine: AsyncEngine, extractor: Extractor) -> Worker[Effect]:
    begin = Transactions(engine)
    return Worker(PostgresJobs(begin), {KIND: reading(Documents(begin), extractor)})


def create_reader_of_meaning(engine: AsyncEngine, encoder: Encoder) -> Worker[Effect]:
    """A loop of its own: who waits for the text of a page does not wait for the meaning of a book."""
    begin = Transactions(engine)
    return Worker(PostgresJobs(begin), {MEANING: understanding(Pages(begin), encoder)})


async def main() -> None:
    """Until it is told to stop. A job that is stopped in the middle is taken again after its lease."""
    stop = asyncio.Event()
    for ending in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(ending, stop.set)
    engine = async_engine(database_url(os.environ))
    try:
        async with asyncio.TaskGroup() as both:
            both.create_task(create_worker(engine, HttpExtractor(os.environ["EXTRACTOR_ORIGIN"])).run(stop))
            encoder = HttpEncoder(os.environ["ENCODER_ORIGIN"])
            both.create_task(create_reader_of_meaning(engine, encoder).run(stop))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    asyncio.run(main())
