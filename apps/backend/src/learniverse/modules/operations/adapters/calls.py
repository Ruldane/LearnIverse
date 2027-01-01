"""Calls to a model, written by functions that also count the ceilings, see ADR 0038."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.operations.domain import Job, JobRefused, ModelCall, ModelResult, SpendingLimits

OPEN = text("""
    SELECT * FROM ops.open_call(
        :job, :attempt, :step, :asked, :purpose, :prompt, :most, :cost, :family, :everybody
    )
""")
CLOSE = text("""
    SELECT ops.close_call(:call, :outcome, :provider, :model, :input, :output, :answer, :cost)
""")


class Begin(Protocol):
    def __call__(self, actor: Actor, /) -> AbstractAsyncContextManager[AsyncConnection]: ...


class PostgresCalls:
    def __init__(self, begin: Begin, limits: SpendingLimits) -> None:
        self._begin, self._limits = begin, limits

    async def open(self, job: Job, call: ModelCall) -> UUID | ModelResult:
        asked = {
            "job": job.id,
            "attempt": job.attempt,
            "step": call.step,
            "asked": call.digest,
            "purpose": call.purpose,
            "prompt": call.prompt,
            "most": call.most_tokens,
            "cost": call.most_cost,
            "family": self._limits.family,
            "everybody": self._limits.everybody,
        }
        async with self._begin(job.actor) as connection:
            row = (await connection.execute(OPEN, asked)).one_or_none()
        if row is None:
            raise JobRefused("access_ended")
        if row.verdict == "sent":
            number: UUID = row.call_id
            return number
        if row.verdict == "kept":
            return ModelResult(
                row.outcome, row.provider, row.model, row.input_tokens, row.output_tokens, row.answer
            )
        raise JobRefused(row.verdict)

    async def close(self, job: Job, call: UUID, result: ModelResult, cost: int | None) -> None:
        told = {
            "call": call,
            "outcome": result.outcome,
            "provider": result.provider,
            "model": result.model,
            "input": result.input_tokens,
            "output": result.output_tokens,
            "answer": result.answer,
            "cost": cost,
        }
        async with self._begin(job.actor) as connection:
            await connection.execute(CLOSE, told)
