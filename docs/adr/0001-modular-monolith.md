# 0001: Build a modular monolith with separate processes

- Date: 2026-12-31
- State: Accepted
- Ticket: T00-a

## Context

A lesson, its evidence, its cost and its audit event must be saved together (stated, blueprint card
[s03](../../references/blueprint/v1/s03.md)). Initial load targets are 10 concurrent users, then 50 concurrent
reads and 10 imports (stated, card [s21](../../references/blueprint/v1/s21.md)). No load was measured yet.

## Options

| | One Python package, several processes | One service per domain |
|---|---|---|
| Lesson and evidence saved together | One SQL transaction | Saga or eventual consistency |
| Isolation of keys, OCR, rendering | Separate processes and containers | Same |
| Cost for a small team | One lockfile, one migration history | Contracts, versions and tracing per service |
| Later extraction | Possible if boundaries hold | Already done |

## Decision

One backend package with modules that own their data, started as distinct processes: api, worker, scheduler,
gateway, mcp and deep-worker. Untrusted parsing, rendering, embeddings and fetching run in their own containers.
PostgreSQL holds data, search and the job queue. No broker, no cache and no vector store are added at start.

We give up independent releases per domain.

## Consequences

- The boundary is only real if a machine checks it. The `boundaries` check rejects forbidden imports.
- Database down: writes stop, jobs keep their lease state and resume. No second system to reconcile.
- Rollback of the choice: a module reached only through `public.py` can be extracted behind the same port.

## Revisit when

- p95 of job acceptance stays above 500 ms, or queue age keeps growing with idle CPU, after tuning.
- A residency rule requires a separate deployment for one region.
