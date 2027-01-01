# 0056: A change is proposed from facts, and an adult decides

- Date: 2027-01-02
- State: Accepted
- Ticket: T13-f

## Context

What an adult wrote stays until they change it ([ADR 0053](0053-what-an-adult-said-can-end-wait-and-go-back.md)). "What was missed" keeps the strips even for a child who finds the lesson again on
days far enough apart, and "A challenge" comes back after each stop ([ADR 0052](0052-the-start-of-a-lesson-is-chosen-once.md)). The blueprint lets the application propose, and keeps the decision for the
person who has the right to take it ([s21a](../../references/blueprint/v1/s21a.md)).

## Options

1. The application changes the answer itself and tells the adult. Quick, and it rewrites the word of a person about their child.
2. A model writes the proposal. It costs money, needs the facts of a child outside (R15), and its reason cannot be checked.
3. A rule reads the finished lessons. A table keeps the proposals and the refusals.
4. The same rule, and no table. It is computed at each reading, from what was done after the adult last wrote.

## Decision

- Option 4. `reasons_to_change` is a function without a database, and the route `GET .../today` of [ADR 0055](0055-what-is-used-today-is-read-by-both.md) gives its result.

| Written | Done since, on later days | Proposed |
|---|---|---|
| "What was missed" | Found without help on two days or more, far enough apart ([ADR 0051](0051-a-skill-is-remembered-from-days-apart.md)) | "The class lesson" |
| "A challenge" | The last lessons stopped before the end, on two days or more | "The class lesson" |

- One step at a time, always towards the class lesson. The application never proposes a challenge nor "What was missed": both say something about a child, so an adult says it first.
- The adult reads the facts, and what the change would give today, from the same computation as a lesson that starts.
- To accept is to write, with the same gesture, the same rule of the version and the same way back as any other change. Only the start changes.
- To keep is to write the same answers again. They get a new version, so a new day, and the facts from before stop to count. A refusal needs nothing more.
- The day is read in the version, a UUID of version 7. A pause or another number of minutes also renews it: the adult was there and saw the proposal.
- Nothing for the child or for an assistant. A proposal repeats what an adult wrote ([ADR 0013](0013-a-brief-is-closed-choices.md)).

## Consequences

- Nothing to migrate, to erase or to repair. An erasure of the answers takes the proposal too.
- A lesson done on the day when the adult wrote never counts, even in the evening. A proposal comes one lesson later in the worst case.
- Nobody can read later that a proposal was refused, or how many times.
- An answer of a connected application proves nothing here either, as in ADR 0051.
- When an accepted lesson waits, the change gives the same lesson, and the page says so.
- Two days for a stop is our choice. No teacher has checked it ([R4](../architecture/risks.md)).
- Failure: with the database stopped, no proposal is shown, and the choices of the adult stay.
- Rollback: previous commit. The page needs the new API.

## Revisit when

A teacher reads the two cases, a second skill exists, or a family asks who refused what.
