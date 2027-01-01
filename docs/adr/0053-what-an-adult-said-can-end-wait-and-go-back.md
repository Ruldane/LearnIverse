# 0053: What an adult said can end, wait, or go back to what it was

- Date: 2027-01-01
- State: Accepted
- Ticket: T13-c

## Context

What an adult says about a subject was true until somebody changed it, and a change lost what was there
([ADR 0013](0013-a-brief-is-closed-choices.md)). The blueprint wants a validity, a pause and a way back
([s21a](../../references/blueprint/v1/s21a.md)). Since T13-b these answers choose the lesson, so a forgotten one has an effect for months.

## Options

1. Every version is kept, with who wrote it. It answers "who decided that?", which nobody asked, and it keeps a history of opinions about a child.
2. A job ends what is over and erases it. One more thing that can stop, and the adult loses what they wrote.
3. A last day and a pause next to the answers, read at the moment of use, and the last five answers that were replaced.

## Decision

- Option 3. One function of PostgreSQL, `learn.counts`, says if the answers are used. The problem on paper, the lesson and the order of an AI lesson all
  ask it, and the page shows its word. No job: a last day that is over stops to count by itself.
- The last day is included. It is a day of UTC, like the days of a lesson ([ADR 0051](0051-a-skill-is-remembered-from-days-apart.md)).
- `learn.former_briefs` keeps three answers and a date. Not who wrote them, nor a pause or a last day: these are not about the child.
- A trigger writes there and the application cannot, so a past that did not happen cannot be written. The trigger follows the same rule as the readers.
- Five at most, never twice the same. Putting one back is a new answer, used at once, without a last day. It follows the rule of the version.
- An erasure takes the answers and what they replaced. It is the only gesture that leaves nothing.
- A change written during a pause stays on pause.

## Consequences

- Failure: with the database stopped, nothing changes, and the page keeps the choices.
- In America, the last day ends in the afternoon or the evening. In Asia, on the next morning.
- A lesson that is open keeps its start ([ADR 0052](0052-the-start-of-a-lesson-is-chosen-once.md)): a pause counts for the next one.
- An operator who changes the three answers by hand, without a person, is refused by PostgreSQL.
- Rollback: previous commit. The previous release works on the new schema, but it uses an answer that is over or on pause. Erase these answers first.

## Revisit when

A family asks who wrote what, or an adult needs more than five.
