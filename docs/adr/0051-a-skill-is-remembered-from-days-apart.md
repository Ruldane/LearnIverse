# 0051: A skill is remembered from days apart, and computed again each time

- Date: 2027-01-01
- State: Accepted
- Ticket: T13-a

## Context

A finished lesson says "found without help here", never "acquired" ([ADR 0019](0019-the-place-in-a-lesson-is-computed.md)), and asks for another day.
Nothing remembered that other day. Chance alone finishes the lesson 9 times in 100 (measured in T06-a). Twice, on two days, it would be about 1 in 100
(computed, if the days do not depend on each other). Five lessons on one evening show one evening.

The blueprint asks for a projection that can be recomputed from the answers ([s07](../../references/blueprint/v1/s07.md)), and forbids a label
([s14](../../references/blueprint/v1/s14.md)).

## Options

1. A table with one row for each child and skill, written when a lesson ends. Quick to read. It can disagree with the answers, it has to be erased and
   repaired with them, and it stays when the rule changes.
2. No table: the rule reads the last fifty finished lessons each time.
3. A model of memory that gives a probability. It needs answers of many children to be set, and it gives a number that looks like a grade.

## Decision

- Option 2. `remembered` in `modules/assessment/domain.py` is a function without a database. It reads days, and whether the last questions were found
  without help.
- Three states, each one a fact: found on one day, found again on days far enough apart, or the last lesson stopped before the end.
- The next day is after 2, 7, 21, then 60 days. Each new day found without help moves to the next wait. An earlier lesson is allowed and changes nothing.
- A lesson that stopped before the end starts the count again, and proposes the next day.
- A lesson proves nothing when a connected application sent one of its answers, or when another release ended it.
- The waits are our choice. No teacher has checked them, and the page says so ([R4](../architecture/risks.md)).
- A route of the page for an adult, `GET .../profiles/{profile_id}/skills`, for the reasons of [ADR 0023](0023-an-adult-reads-facts-and-the-child-knows.md).
  The child was already told that the adults can see their answers. The child reads this too with T13-b.

Given up: speed for a very long history, and any fine measure between two states.

## Consequences

- Nothing to migrate, to erase or to repair: without the answers, nothing is remembered.
- A day is a day of UTC. A lesson at half past midnight in Paris counts for the day before. With waits of two days or more, this moves a proposal by one
  day and never makes two days out of one evening in Europe. In America, an evening can be cut in two: the wait of two days still protects the count.
- When the path of a lesson changes, the old lessons are read with the new path. The version kept with each lesson has to choose, as in ADR 0023.
- Only one skill exists. A second one (T13-d) has to say which lesson is about which skill.

## Revisit when

A teacher reads the waits, or the route takes more than 200 ms for one child, measured at the API.
