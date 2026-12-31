# 0006: One database role per purpose, migrations that only go forward

- Date: 2026-12-31
- State: Accepted
- Ticket: T02-a

## Context

Blueprint card [s07](../../references/blueprint/v1/s07.md) asks for one privileged step that creates databases, owners,
restricted roles and extensions, then repeatable migrations (stated). The runtime role must not own a table, otherwise row
level security can be bypassed. A script of the PostgreSQL image runs on an empty volume only (documented by the image).

## Options

1. One role for everything. Simple, and one injected query can drop or read everything.
2. One role per purpose, created once by the image. A new role or password later needs a new volume.
3. As 2, with a script that can run again on a database in use.

For going back: a `downgrade` in each migration, or migrations that only go forward.

## Decision

- Option 3, `infra/db/roles.sql`: `learniverse_owner` for migrations, `learniverse_app` for the application,
  `learniverse_identity` for the sign-in service in its own database. Each process mounts its own password only.
- Alembic runs in the one-shot `migrate` service. All pending migrations share one transaction and one lock.
- No `downgrade`. It would delete learner data and would never be tested for real. A migration stays compatible with the
  previous release (s07, step 5), so rolling back means starting the previous image on the newer schema.
- The API accepts a schema that is equal or newer, and reports itself not ready with an older one. Revisions are
  numbered `0001`, `0002`, without branches.
- PostgreSQL 18 with pgvector 0.8.7. Version 1.0.0 is three weeks old and vectors are first used in T10.
- The built-in `C.UTF-8` sort order, so that an update of the system image cannot break an index. Sorting names in the order
  of a language is asked for in the query that needs it.

## Consequences

- An operation that refuses transactions, such as `CREATE INDEX CONCURRENTLY`, needs a change in `migrations.py` first.
- A migration gives up after waiting 10 seconds for a lock, and the API then does not start. Run it again.
- Compose starts the API after `migrate` succeeds. A database that stops later only makes the API not ready.
- Rollback of this ticket: the previous commit. The volume stays.

## Revisit when

A migration must rewrite a table too large for one transaction, or several versions of the API run at once.
