# 0012: A refused call is counted, without a child and without what was sent

- Date: 2026-12-31
- State: Accepted
- Ticket: T03-c

## Context

An application connected by an adult can insist on what it has no right to. Somebody who runs Learniverse must be able to see
it. The blueprint plans a table `ops.audit` for calls that cost or change something. No action does that yet: today only
refusals are worth a trace. A trace is also one more place where the words of a child could end.

## Options

1. A line in the log of the process. Nothing to build, but no fixed end, no link with the deletion of an account, and a client
   that insists fills the log.
2. One row for each refusal, with its time and the child. Precise, but it draws the habits of a child, and it grows without
   limit.
3. One row for an hour, a channel, an action, a code and an adult, with a count.

## Decision

- Option 3, in `ops.refusals`. No child, no space, no token, no input, no field name. An action that the catalog does not know
  is written as unknown, because its name could be any text. PostgreSQL refuses anything that does not look like a code.
- The dispatcher does it, once for all channels. The channel only says its own name.
- The application calls `ops.record_refusal`, which reads the adult from the transaction. It has no right on the table: it
  can neither read, change nor erase a trace. The operator reads it, see [database](../data/database.md#read-the-refusals).
- Each new refusal erases what is older than 30 days. There is no job to forget. Without a new refusal, old rows stay.
- The answer never waits for a success of the trace. If it cannot be written, one line of the log says so, without a name.
- The list of tools and the refusal read the same condition, the rights of the caller. The list is marked private and
  immediately old, so that nothing between the server and a client gives it to somebody else.
- `audit_kind` stays `none` in the catalog: a trace of what succeeded comes with the first action that writes.

## Consequences

- Failure: a stopped database already refuses the token or the session before any action, with 503. The trace is lost only
  if it stops in between.
- A refusal costs one more transaction. An answer costs nothing more.
- A wrong token, a wrong password or a closed session is refused before the dispatcher: not counted here.
- For a child who acts, the adult of the session is written. When no child is open to assistants, the token is worth nobody
  and the adult stays empty.
- Code that runs inside the API could add false rows, or name another adult: same limit as risk R14.
- Rollback: go back to the previous commit. Migration 0006 only adds. The previous release was started on the new schema.

## Revisit when

An action writes, costs or sends something: `ops.audit` then links a request, a purpose and an outcome. Or when an alert or a
screen needs these numbers.
