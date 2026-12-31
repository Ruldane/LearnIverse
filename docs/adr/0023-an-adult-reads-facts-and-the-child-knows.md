# 0023: An adult of the family reads facts about a lesson, and the child knows it

- Date: 2026-12-31
- State: Accepted
- Ticket: T06-f

## Context

The answers of a child and what they say about them could be read by this child only
([ADR 0019](0019-the-place-in-a-lesson-is-computed.md), [ADR 0021](0021-what-a-child-says-is-kept-as-their-word.md)). They were
kept to choose the next question. Showing them to an adult is a new purpose, and the page told the child nothing about it. An
adult needs to see what happened to help. A summary such as "weak in fractions" would be a label drawn from a few answers
([s14](../../references/blueprint/v1/s14.md)).

## Options

1. A result for each child: a score, a level, a curve. Quick to read, and it says more than seven answers can prove.
2. The answers of the last lessons as they were given, for one child at a time.
3. Nothing before the child agrees each time. Strong for the child, but an adult answers for a young child, and a refusal would
   be visible.

For the way in: an action of the catalog, or a route of the page.

## Decision

- Option 2. The last five lessons: the day, how each ended, and for each answer the two pieces, whether the strips were there,
  what was chosen, what the child said, and whether an application sent it. No score, no level, no comparison between children.
- The child is told before they answer. The lesson page says at each question that the adults of the family can see the
  answers, and says it again where the child explains a choice. `lesson_start` and `explanation_submit` ask an application to
  say it. Nothing can force an application.
- PostgreSQL decides. Migration 0016 adds a rule for reading, for an adult of the family, next to the one of the child. It is
  for `SELECT` only, so an adult cannot answer, explain or end a lesson.
- The rule opens a whole family. So each query names the child, and the route first checks that this child is in the family.
- A route of the page, `GET .../profiles/{profile_id}/lessons`, and no action: an application acts for one child and never as
  the adult, as in [ADR 0013](0013-a-brief-is-closed-choices.md).
- A lesson is closed on the page until the adult opens it. A brother or a sister may stand next to them.

## Consequences

- Lessons done before this change are shown too, although their page did not say it. Every account is fictional today, so
  nobody was misled. With real families, such a change would have to start with new lessons only.
- A query of a child that forgets to name the child is still safe: the rule for adults needs a session without a child.
- The state of an old lesson is computed again with the path of today. When the path changes, the version kept with the
  session has to choose the right one.
- A child cannot hide or erase an answer. Erasing comes with the profile, in T18.

## Rollback

Go back to the previous commit. It never asks as an adult, and its browser tests pass on schema 0016. To remove the reading from
the base too, a new migration drops the three rules `read_by_an_adult`.
