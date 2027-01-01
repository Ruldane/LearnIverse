# 0038: A call is written before it is sent, and counts at its most until its price is known

- Date: 2027-01-01
- State: Accepted. The unit of the ceilings changed with [ADR 0042](0042-a-ceiling-is-in-money.md)
- Ticket: [T11-b](../tickets/T11/T11-b.md)

## Context

A job can run twice, its effect cannot ([ADR 0016](0016-a-job-is-finished-by-its-last-claim.md)). A call to a provider is outside of that promise:
it can be paid twice (R7). The gateway has no database ([ADR 0037](0037-one-process-asks-a-provider.md)), so it remembers nothing.

## Options

1. The gateway keeps the receipts in a file or a database. It then holds data, a password or a volume, which ADR 0037 refused.
2. Who asks writes the receipt in PostgreSQL, where the job already is. No new service.
3. The provider is asked to recognise a repeated order. Not every provider does, and the promise would belong to somebody else.

## Decision

Option 2.

- **A receipt is born `unknown`**, with the most that the order can cost. It is committed before the order is sent. The answer then corrects it.
  A stop at any moment leaves the truth behind, and nothing has to repair it.
- **A step of a job has one call.** The next attempt gets what the first one got, `unknown` included. Only `unavailable`, where nothing was done,
  opens a new call. A repair is a step with another name.
- **The answer is kept until the job ends**, so that a worker that stops after it does not pay again. A trigger erases it with the end of the job.
- **The ceilings are counted in the same transaction**, one order at a time, over the last 24 hours: for the family, and for everybody. An order
  that could pass one is refused before it is sent.
- **The most is counted in bytes.** A token is at least one byte of text, so the bytes of the order, 1,000 for what a provider adds, and the
  ceiling of the answer are above the real figure. It is large: about three times for French. It counts only while the answer is not known.
- **What was spent outlives the family**, without its name: otherwise erasing a space would give its tokens back. 90 days, then erased.

## Consequences

One order at a time passes the count, for a few milliseconds. The call itself is outside.
An `unknown` is never recovered by itself: its job ends, and a person may ask for a new one.
Ceilings are in tokens, not in money. Money needs the prices of a real model. The owner also sets a ceiling at the provider.
Failure path: the database not reached before, nothing is sent and the job tries later. Not reached after, the call stays `unknown`.
Migration: 0025 adds two tables, two functions and a trigger. Rollback: previous commit, which ignores them.

## Revisit when

Orders wait for each other at the count, or a provider proves that it recognises an order that is sent twice.
