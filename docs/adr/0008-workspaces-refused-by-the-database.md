# 0008: The database itself refuses the rows of another workspace

- Date: 2026-12-31
- State: Accepted
- Ticket: T02-c

## Context

Every piece of work of a family will be stored in shared tables. One forgotten condition in one query would show it to
another family. Card [s07](../../references/blueprint/v1/s07.md) asks for row security with the workspace given by the
transaction (stated). A person belongs to one to five workspaces (assumed).

## Options

1. Conditions in each query. Nothing to learn, but one omission is a leak.
2. Row security that compares each row with the workspace named by the API, as in the example of the card. An omission is
   harmless, but an API that forwards an identifier taken from an address opens the space of somebody else.
3. Option 2, and PostgreSQL also checks that the person belongs to that workspace.
4. One database or schema per family. The strongest wall, but each migration runs once per family.

## Decision

- Option 3. A transaction says who acts (`app.user_id`) and where (`app.workspace_id`). `iam.allowed_workspace()` returns the
  workspace only when an active membership exists. Policies compare rows with it, once per query.
- Both values end with the transaction, so a connection of the pool keeps nothing.
- Row security is enabled and forced, so it holds for the owner of the tables too.
- `learniverse_app` cannot write workspaces nor memberships. `iam.open_family()` is the only door: it opens a space for
  the person who acts, and makes them its guardian.
- A person opens one family space. A unique index holds this, so a double click or a retry is harmless and needs no
  idempotency key. Belonging to several families stays possible.
- A space has no name, no region and no status today: nothing would read them.

## Consequences

- Limit: PostgreSQL trusts the API about who acts. Code that runs inside the API could name somebody else. The wall
  stops forgotten conditions and forged identifiers, not a hostile API.
- Limit: `iam.users` and `iam.sessions` are read before anybody is known, so they have no row security.
- Failure: no person or no membership gives zero rows and no error. The API answers as if nothing existed, which also
  hides that the space exists.
- Membership is read at the start of each query. A person removed during a long task must be checked again before its
  result is published.
- A view runs with the rights of its owner by default. The test of the catalogue refuses any view until one is needed.
- Migration 0003 only adds tables. Rollback: the previous commit accepts a newer schema.

## Revisit when

One person belongs to hundreds of workspaces, or a second process with other rights needs these tables (T05).
