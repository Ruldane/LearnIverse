"""A worker process that the tests stop, pause or wake up. Its work ends when a line arrives."""

import asyncio
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.modules.operations.adapters.jobs import Effect, PostgresJobs
from learniverse.modules.operations.public import Job, Worker
from tests.integration.conftest import url

NOTE = text("INSERT INTO public.notes (workspace_id, body) VALUES (iam.allowed_workspace(), :body)")


def writes(body: str) -> Effect:
    async def effect(connection: AsyncConnection) -> None:
        await connection.execute(NOTE, {"body": body})

    return effect


async def main(database: str, lease: float) -> None:
    async def work(_: Job) -> Effect:
        print("started", flush=True)
        await asyncio.to_thread(sys.stdin.readline)
        return writes("from the process")

    engine = async_engine(url("learniverse_app", database))
    try:
        await Worker(PostgresJobs(Transactions(engine)), {"note": work}, lease=lease).once()
    finally:
        await engine.dispose()
    print("ended", flush=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], float(sys.argv[2])))
