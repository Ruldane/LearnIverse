# 0017: A change and its receipt are one transaction, for every channel

- Date: 2026-12-31
- State: Accepted
- Ticket: T05-b

## Context

A page, an assistant or a network sends the same request again when an answer is lost. Doing it twice, or bringing back an old
wish after a newer one, is a defect. The blueprint asks for one key for each request, common to all channels (stated, card
[s08](../../references/blueprint/v1/s08.md)). Until now the catalog refused every action that writes, because nothing protected
a change ([ADR 0010](0010-one-contract-per-action.md)).

Inputs: a repeat comes within seconds or minutes (assumed). Changes are small and quick. Long work is a job
([ADR 0016](0016-a-job-is-finished-by-its-last-claim.md)).

## Options

1. Each action takes care of repeats. A choice is naturally the same twice, but a late copy still undoes a newer choice, and
   each new action can forget the rule.
2. A receipt written before the change and completed after it, in short transactions, as the blueprint draws it. Needed when
   the change waits for a model. A stop between the two leaves a receipt that nobody can explain.
3. The receipt and the change in one transaction.

## Decision

- Option 3, in `ops.receipts`, for changes that only touch our database. The dispatcher does it, so no action can forget it.
- The key is the space, the child, the adult of the session, the action and `request_id`. The channel is not part of it.
- A second copy waits for the first, then gets the same answer. Another content under the same identifier is refused with
  `request_reused`. Rights and access are asked again before a kept answer is given.
- A refusal or a failure undoes the receipt with the change: the same request can then be tried again.
- `request_id` is a field of the input on every channel. The blueprint puts it in a header for HTTP. One field gives one
  schema, one check and one test for both channels.
- An adapter keeps opening its own transaction. During a change, `Transactions` gives it the shared one, and refuses anybody
  else than the person of the change. No action has to know about receipts.
- The table holds a digest of the request, and the answer, at most 4000 characters. The answer of a change is made of
  identifiers and codes. It never holds the words of a child: whoever adds an action that writes checks it.
- A receipt ends after a day, at the next change of the same child. Later, the same identifier counts as a new wish.
- `teacher_choose` is the first action that writes, on the page and as an MCP tool, with its own right `teacher:write`. The
  route `PUT /api/v1/teacher` is gone. [ADR 0015](0015-a-child-chooses-a-written-teacher.md) left it out of the catalog for
  this reason only.
- The page sends a lost change once more, with the same identifier, then says that it does not know.

## Consequences

- An assistant opened by the adult can change the teacher of the child. The client learns that the tool writes, and can ask
  before each call. The adult can refuse the right when connecting it.
- A model can invent an identifier that it already used. With another content it is refused. With the same content within a
  day it gets the old answer, and the change is not made again. The description of the field says so.
- A change holds a connection while it runs. An action that waits for something outside must not be one: it asks for a job.
- `audit_kind` stays `none`. A receipt says who changed what kind of thing for one day. A lasting audit comes with the first
  action that costs or sends something.
- The routes of the adult (spaces, profiles, briefs) are not in the catalog and keep their own protections.
- A page left open during the update cannot choose until it is loaded again: it says that there was no clear answer.
- Rollback: go back to the previous commit. Migration 0011 adds a table that the previous release ignores. It was started on the
  new schema.

## Revisit when

An action that writes needs a model, an approval or a payment: option 2 with a durable state is then needed, and a receipt from
the provider (risk R7).
