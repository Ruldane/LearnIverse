"""The loop of a worker: take a job, keep it while working, then write its effect once."""

import asyncio
import logging
import random
from collections.abc import Awaitable, Callable, Mapping
from contextlib import suppress

from learniverse.kernel.errors import Unavailable
from learniverse.modules.operations.domain import Job, JobRefused
from learniverse.modules.operations.ports import JobQueue

LEASE_S = 60.0
IDLE_S = 1.0
FIRST_RETRY_S = 5.0
log = logging.getLogger(__name__)


def retry_delay(attempt: int) -> float:
    """5 s then 20 s, more or less a half: jobs that failed together do not come back together."""
    return FIRST_RETRY_S * 4.0 ** (attempt - 1) * random.uniform(0.5, 1.5)


class Worker[Effect]:
    """`work` prepares an effect and writes nothing. After a stop it runs again, its effect does not."""

    def __init__(
        self,
        queue: JobQueue[Effect],
        work: Mapping[str, Callable[[Job], Awaitable[Effect]]],
        *,
        lease: float = LEASE_S,
        idle: float = IDLE_S,
    ) -> None:
        self._queue, self._work = queue, work
        self._lease, self._idle = lease, idle

    async def run(self, stop: asyncio.Event) -> None:
        """Until `stop`. The job in progress is ended first."""
        while not stop.is_set():
            try:
                busy = await self.once()
            except Unavailable as error:
                log.warning("jobs not reachable: %s", error)
                busy = False
            if not busy:
                with suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), self._idle)

    async def once(self) -> bool:
        """False when no job is waiting."""
        job = await self._queue.claim(list(self._work), self._lease)
        if job is None:
            return False
        retry_in = None
        try:
            if await self._attempt(job):
                return True
            failure = "access_ended"
        except Unavailable:
            failure, retry_in = "unavailable", retry_delay(job.attempt)
        except JobRefused as refusal:
            failure = refusal.code
        except Exception as error:
            # Only the kind of error: its text can hold the words of a child.
            log.error("job %s broke: %s", job.id, type(error).__name__)
            failure = "broken"
        log.warning("job %s, %s, attempt %d not finished: %s", job.id, job.kind, job.attempt, failure)
        await self._queue.give_up(job, failure, retry_in)
        return True

    async def _attempt(self, job: Job) -> bool:
        if not await self._queue.hold(job, self._lease):
            return False
        work = asyncio.ensure_future(self._work[job.kind](job))
        try:
            # Three chances to renew before the lease ends.
            while not (await asyncio.wait({work}, timeout=self._lease / 3))[0]:
                if not await self._queue.hold(job, self._lease):
                    return False
            return await self._queue.finish(job, work.result())
        finally:
            work.cancel()
            await asyncio.gather(work, return_exceptions=True)
