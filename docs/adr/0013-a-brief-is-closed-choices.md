# 0013: What an adult says about a child is a set of closed choices

- Date: 2026-12-31
- State: Accepted
- Ticket: T04-a

## Context

The blueprint wants an adult to say how a child learns, in their own words, with versions, a validity, a pause and a private
note. A note about a child is the most sensitive text of the product. Risk R2 says that nothing describes who holds the key that
would encrypt it. Two children must still get two different first activities in T04-b, without a model.

## Options

1. A free text, encrypted. It needs an owner of the key, its rotation, its backup and a restore that works: none exists.
2. A free text in clear, "for now". It would be in every backup, and it would stay.
3. Closed choices, for each subject: where a lesson starts, the first help, the time.

## Decision

- Option 3, in `learn.briefs`. Page, server and database refuse anything outside the lists, so R2 is not opened by this table.
  It must be settled before the first free note.
- One row for a child and a subject: a child can be ahead in one and behind in another.
- Only adults of the family read it. "Start with what was missed" can sound like a label, so neither a session of the child
  nor an application connected by the adult receives it. PostgreSQL decides it, not the page.
- The current answers only. No history, no author and no date: nothing uses them yet. The first session will keep its own copy
  of what it used.
- Each write gives a new random `version`. A change says which version was read: a page that is late is refused and shows what
  is written now. Erasing and writing again never gives the old version back.
- These are routes of the page, not actions of the catalog. An application must not write what an adult thinks of a child.

## Consequences

- Failure: with the database stopped, nothing is saved, the page says so and keeps the choices.
- The tutor works in a session of the child, which cannot read this table. T04-b needs one narrow way to apply the brief on
  the server without showing it.
- An adult cannot explain why. A new choice needs a change in the page, the server, and for two of them the database.
- An erasure does not ask for the version: the last word is to erase.
- Rollback: go back to the previous commit. Migration 0007 only adds a table that the previous release does not read. It was
  started on the new schema.

## Revisit when

The closed choices are not enough for a real family, or R2 has an owner for the key.
