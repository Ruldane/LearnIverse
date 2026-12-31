---
name: data-architecture
description: Use when creating or changing a Learniverse table, index, migration, row level security policy, retention rule, job queue or backup, or when a query is slow or returns another workspace.
---

# Data architecture

A learner row that another family can read is the worst defect this product can have.

## Inputs

The ticket, blueprint card `s07`, the module map for ownership, the latest migration. Read `ddia-systems` for concurrency
and `supabase-postgres-best-practices` for PostgreSQL when they are installed.

## Steps

1. Name the owning module, the retention, the deletion path and who reads the data.
2. Put `workspace_id` in the primary key and in composite foreign keys, so a link across workspaces is impossible.
3. Enable and force row level security, with `USING` and `WITH CHECK`. The runtime role owns nothing and cannot bypass it.
4. Add the profile or grant condition. A workspace filter alone lets siblings read each other.
5. Write the negative tests first: no context, two workspaces, two profiles of one family, a reused connection.
6. Change a stored contract in steps: add nullable, write both, backfill, switch reads, remove in a later release.
7. Read the plan of the main query on realistic volume before adding an index.

## Output

One migration, its tests on real PostgreSQL from an empty base and from the previous version, the rollback window, and
`docs/data/<module>.md`.

## Failure scenario

The test passes because it runs as the table owner. Run it with the runtime role, otherwise it proves nothing.
