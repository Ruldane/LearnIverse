"""A worker process that asks a gateway which never answers. The tests kill it there."""

import asyncio
import sys

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.ai.gateway.budgets import Accounts
from learniverse.ai.gateway.contracts import Answer, Order
from learniverse.modules.operations.adapters.calls import PostgresCalls
from learniverse.modules.operations.adapters.jobs import Effect, PostgresJobs
from learniverse.modules.operations.public import Job, SpendingLimits, Worker
from tests.fakes.provider import order
from tests.integration.conftest import url


class Silent:
    async def ask(self, order: Order) -> Answer:
        print("sent", flush=True)
        await asyncio.sleep(600)
        raise AssertionError


async def main(database: str) -> None:
    begin = Transactions(async_engine(url("learniverse_worker", database)))
    accounts = Accounts(Silent(), PostgresCalls(begin, SpendingLimits(10**9, 10**9)))

    async def work(job: Job) -> Effect:
        await accounts.step(job, "plan").ask(order())
        raise AssertionError

    await Worker(PostgresJobs(begin), {"note": work}, lease=1.5).once()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
