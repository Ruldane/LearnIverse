"""The process that does the long work that somebody asked for. Its role reads no table, see ADR 0028."""

import asyncio
import logging
import os
import signal

from sqlalchemy.ext.asyncio import AsyncEngine

from learniverse.adapters.gateway.client import HttpGateway
from learniverse.adapters.mail.client import HttpPostbox, NoPostbox
from learniverse.adapters.postgres.connection import async_engine, database_url
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.ai.gateway.budgets import Accounts
from learniverse.ai.gateway.contracts import Gateway
from learniverse.ai.writer.drafting import drafting
from learniverse.ai.writer.writing import Writer
from learniverse.bootstrap.secret_files import secret
from learniverse.bootstrap.spending import spending_limits
from learniverse.modules.ingest.adapters.desk import PostgresDesk as Documents
from learniverse.modules.ingest.adapters.extractor import HttpExtractor
from learniverse.modules.ingest.adapters.fetcher import HttpFetcher
from learniverse.modules.ingest.adapters.import_desk import KIND as ADDRESS
from learniverse.modules.ingest.adapters.import_desk import PostgresImportDesk
from learniverse.modules.ingest.adapters.readings import KIND
from learniverse.modules.ingest.public import Extractor, Fetcher, importing, reading
from learniverse.modules.lessons.adapters.draft_desk import KIND as LESSON
from learniverse.modules.lessons.adapters.draft_desk import PostgresDraftDesk
from learniverse.modules.lessons.adapters.facts import WrittenFacts
from learniverse.modules.operations.adapters.calls import PostgresCalls
from learniverse.modules.operations.adapters.jobs import Effect, PostgresJobs
from learniverse.modules.operations.public import SpendingLimits, Worker
from learniverse.modules.retrieval.adapters.desk import KIND as MEANING
from learniverse.modules.retrieval.adapters.desk import PostgresDesk as Pages
from learniverse.modules.retrieval.adapters.encoder import HttpEncoder
from learniverse.modules.retrieval.public import Encoder, understanding
from learniverse.modules.safeguarding.adapters.alerts import PostgresAlertDesk
from learniverse.modules.safeguarding.public import AlertSender
from learniverse.modules.sources.adapters.lookout import HttpLookout
from learniverse.modules.sources.adapters.looks import PostgresLookDesk
from learniverse.modules.sources.adapters.written import WrittenSources
from learniverse.modules.sources.public import Watch


def create_worker(engine: AsyncEngine, extractor: Extractor) -> Worker[Effect]:
    begin = Transactions(engine)
    return Worker(PostgresJobs(begin), {KIND: reading(Documents(begin), extractor)})


def create_opener(engine: AsyncEngine, fetcher: Fetcher) -> Worker[Effect]:
    """A loop of its own: a site that answers after a minute holds no page that an adult sent."""
    begin = Transactions(engine)
    return Worker(PostgresJobs(begin), {ADDRESS: importing(PostgresImportDesk(begin), fetcher)})


def create_reader_of_meaning(engine: AsyncEngine, encoder: Encoder) -> Worker[Effect]:
    """A loop of its own: who waits for the text of a page does not wait for the meaning of a book."""
    begin = Transactions(engine)
    return Worker(PostgresJobs(begin), {MEANING: understanding(Pages(begin), encoder)})


def create_writer(engine: AsyncEngine, gateway: Gateway, limits: SpendingLimits) -> Worker[Effect]:
    """A loop of its own too: a model can take minutes to write."""
    begin = Transactions(engine)
    receipts = Accounts(gateway, PostgresCalls(begin, limits))
    work = drafting(PostgresDraftDesk(begin), WrittenFacts(), receipts, Writer())
    return Worker(PostgresJobs(begin), {LESSON: work})


def create_alert_sender(engine: AsyncEngine, mailer: str | None) -> AlertSender:
    """A loop of its own: nothing that is slow may hold an alert. Without a mailer, it waits and says so."""
    return AlertSender(
        PostgresAlertDesk(Transactions(engine)), HttpPostbox(mailer) if mailer else NoPostbox()
    )


def create_watch(engine: AsyncEngine, fetcher_origin: str) -> Watch:
    """A loop of its own, and a slow one: nobody waits for it."""
    return Watch(WrittenSources(), PostgresLookDesk(Transactions(engine)), HttpLookout(fetcher_origin))


async def main() -> None:
    """Until it is told to stop. A job that is stopped in the middle is taken again after its lease."""
    stop = asyncio.Event()
    for ending in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(ending, stop.set)
    limits = spending_limits(os.environ)
    gateway = HttpGateway(os.environ["GATEWAY_ORIGIN"], secret(os.environ, "GATEWAY_TOKEN_FILE"))
    engine = async_engine(database_url(os.environ))
    try:
        async with asyncio.TaskGroup() as loops:
            loops.create_task(create_worker(engine, HttpExtractor(os.environ["EXTRACTOR_ORIGIN"])).run(stop))
            loops.create_task(create_opener(engine, HttpFetcher(os.environ["FETCHER_ORIGIN"])).run(stop))
            encoder = HttpEncoder(os.environ["ENCODER_ORIGIN"])
            loops.create_task(create_reader_of_meaning(engine, encoder).run(stop))
            loops.create_task(create_writer(engine, gateway, limits).run(stop))
            loops.create_task(create_alert_sender(engine, os.environ.get("MAILER_ORIGIN")).run(stop))
            loops.create_task(create_watch(engine, os.environ["FETCHER_ORIGIN"]).run(stop))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    asyncio.run(main())
