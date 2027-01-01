"""The process that does the long work that somebody asked for. Its role reads no table, see ADR 0028."""

import asyncio
import logging
import os
import signal

from sqlalchemy.ext.asyncio import AsyncEngine

from learniverse.adapters.postgres.connection import async_engine, database_url
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.modules.ingest.adapters.desk import PostgresDesk
from learniverse.modules.ingest.adapters.extractor import HttpExtractor
from learniverse.modules.ingest.adapters.readings import KIND
from learniverse.modules.ingest.public import Extractor, reading
from learniverse.modules.operations.adapters.jobs import Effect, PostgresJobs
from learniverse.modules.operations.public import Worker


def create_worker(engine: AsyncEngine, extractor: Extractor) -> Worker[Effect]:
    begin = Transactions(engine)
    return Worker(PostgresJobs(begin), {KIND: reading(PostgresDesk(begin), extractor)})


async def main() -> None:
    """Until it is told to stop. A job that is stopped in the middle is taken again after its lease."""
    stop = asyncio.Event()
    for ending in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(ending, stop.set)
    engine = async_engine(database_url(os.environ))
    try:
        await create_worker(engine, HttpExtractor(os.environ["EXTRACTOR_ORIGIN"])).run(stop)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    asyncio.run(main())
