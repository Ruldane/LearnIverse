# 0003: Import the master plan as short cards

- Date: 2026-12-31
- State: Accepted
- Ticket: T00-a, implemented by T00-b2

## Context

`LEARNIVERSE_MASTER_PLAN.md` is the primary specification. It has 2,207 lines (measured), above the
400 line limit, and would fill an agent context for no benefit. A clone must still contain the specification.

## Options

1. Commit the plan and add an exception to the size check. Simple, but every agent is tempted to load it.
2. Commit the 28 cards and the index produced by the section 23 splitter. Keep the original out of Git.

## Decision

Option 2. The original stays in the owner's folder and is ignored by Git. The cards are the versioned
reference. Their source digest is recorded in [references/blueprint/README.md](../../references/blueprint/README.md).

## Consequences

- The cards are a French snapshot. Active technical documentation is in English under `docs/`.
- A card is never edited. A change of design is an ADR, or a new `v2` folder with a visible diff.
- Rollback: none needed, the original is unchanged.

## Revisit when

The owner delivers a new edition of the plan.
