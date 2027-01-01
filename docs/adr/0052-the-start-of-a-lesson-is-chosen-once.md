# 0052: The start of a lesson is chosen once, from what an adult said and from days

- Date: 2027-01-01
- State: Accepted
- Ticket: T13-b

## Context

Every child started the lesson on fractions with the same strips. What an adult says about maths chose one problem on paper only
([ADR 0014](0014-the-server-applies-a-brief-without-showing-it.md)), and what is remembered chose nothing ([ADR 0051](0051-a-skill-is-remembered-from-days-apart.md)).
The blueprint gives an order ([s21a](../../references/blueprint/v1/s21a.md)): what an adult allowed first, then what was observed lately. An
observation can adapt one session. It never rewrites what the adult wrote.

## Options

1. Skip the first part. Short. But two right answers out of three are found by chance 3 times in 8 (computed), and the day would count as one found
   without help.
2. Another written path, with the same rows and the same order of the right sides, in the second situation and with other numbers.
3. Change the next question after each answer. It needs a measure of difficulty for each question, and nobody has measured one.

## Decision

- Option 2. `UNIT_FRACTIONS_IN_PIZZAS` has eight new questions. A test compares the shape of both paths, so what is proven about guessing holds for both.

| An adult said | Nothing yet, or found on one day | Found again on another day | The last lesson stopped before the end |
|---|---|---|---|
| Nothing, or "the class lesson" | Strips | Pizzas | Strips |
| "What was missed" | Strips | Strips | Strips |
| "A challenge" | Pizzas | Pizzas | Strips |

- The last column is the only place where an observation wins over an adult, for one lesson. What the adult wrote stays, and comes back after the next
  lesson that is finished without help.
- The choice is made when a lesson starts and kept in `tutor.sessions.lesson`. A change of the adult counts for the next one.
- A lesson that an adult accepted is done as they read it.
- The child receives the question, never the choice or its reason. The adult reads the effect of "a challenge" where they choose it.
- At the end, `again_on` gives the child the day of ADR 0051. Doing it again earlier is always possible.

## Consequences

- No migration: the column existed, with a name in it.
- "A challenge" is not shorter. It is another situation with closer numbers.
- The path counts a row of three right answers among five questions. One mistake at the third question is enough to stop before the end, on both paths.
  The next lesson then starts with strips. This comes from ADR 0019. A teacher has to say whether it is too hard ([R4](../architecture/risks.md)).
- This repository is public: somebody who reads it can tell from the pizzas what led to them, as in ADR 0014.
- A release that does not know the name of a path ends the lesson and starts another one. The answers stay.

## Rollback

Previous commit. It reads every written lesson as strips, so first end the open ones in pizzas, as the operator:
`UPDATE tutor.sessions SET ended_at = now() WHERE ended_at IS NULL AND lesson = 'unit_fractions_in_pizzas'`.

## Revisit when

A teacher reads both paths, or a second skill exists (T13-d).
