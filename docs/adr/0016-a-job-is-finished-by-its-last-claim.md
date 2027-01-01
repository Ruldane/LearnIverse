# 0016: A job is finished by its last claim, in the transaction that writes its effect

- Date: 2026-12-31
- State: Accepted
- Ticket: T05-a

## Context

A lesson, a scan or a print takes longer than a request. A worker can be stopped, paused by the computer, or cut from the
database at any moment. The invariant: the effect of a job and its state "completed" are written together, once, by the worker
that holds the job, while the person who asked still has access.

A lease alone does not give it. Worker A is paused, its lease ends, worker B finishes, A wakes up and writes again.

Inputs: one computer and a few families (stated). A few jobs each minute at most, each between a second and some minutes
(assumed). Nothing here was measured under load.

## Options

1. Do the work inside the request. Nothing to build, but a closed page or a restart loses it.
2. A message broker. Known tools, but one more service, and a message and a row of PostgreSQL cannot be written together.
3. One table in PostgreSQL, a lease, and a number that grows at each claim.

## Decision

- Option 3, in `ops.jobs`, as [ADR 0001](0001-modular-monolith.md) planned. No new service.
- A claim takes the oldest job that is due and that no other worker is taking (`FOR UPDATE SKIP LOCKED`), adds one to its
  number of attempts, and commits at once. Renewing, finishing and giving up need that number: an old worker no longer has it.
- The work prepares an effect and writes nothing. To finish, one transaction completes the job, which locks it, then writes the
  effect. Both exist or none.
- Access is asked again before the work, at each renewal (a third of the lease) and in the last transaction, with the identity
  of the person who asked, never one of the worker. The effect is written under the same row rules as a request of that person.
- Three attempts in all. Only a dependency that does not answer is tried again, after about 5 then 20 seconds. A refusal or a
  defect ends the job. A job that stops its worker three times ends too, with the code `worker_lost`.
- The same person, space, child, kind and target give the same job. A new try after a failure needs a new target.
- The row holds identifiers and codes. What the job is about stays in the table of its module.
- The application has no right on the table, only five functions. The rules of the table also bind these functions: a finished
  job never moves, and only the person who asked can complete one.

## Consequences

- The work can run twice, its effect cannot. A call to somebody else's server is not covered: it can happen twice and cost
  twice. T11 needs a receipt before it calls again (risk R7).
- Database stopped: the worker waits and tries again. An attempt in progress is lost and counted.
- A work that blocks the event loop cannot renew its lease. Heavy computing goes to a thread or another process.
- A claim gives identifiers of any family to whoever has the role of the application. It gives no content.
  Since [ADR 0028](0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md), only the role of the worker can claim.
  With the first one, it gets its own role and only that role can claim, see R14 in [risks](../architecture/risks.md).
- Finished jobs stay until the child, the account or the space goes. No other end exists yet.
- Rollback: go back to the previous commit. Migration 0010 adds a table and functions that the previous release ignores. It was
  started on the new schema.
- Proof: `test_jobs.py` and `test_worker.py`, with real processes that are killed, paused and woken up.

## Revisit when

The oldest waiting job is regularly older than a minute while the processor is idle, or the number of finished jobs makes the
table larger than those of the lessons. Both are read with the query of [database](../data/database.md#read-the-jobs).
