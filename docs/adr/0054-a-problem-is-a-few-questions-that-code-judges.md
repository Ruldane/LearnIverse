# 0054: A problem is a few short questions that code judges

- Date: 2027-01-01
- State: Accepted
- Ticket: T13-d

## Context

Two children of one family already get two different first problems ([ADR 0014](0014-the-server-applies-a-brief-without-showing-it.md)), on paper, and nothing
corrects them. The blueprint wants them answered, the difficulty located, and the child to say which constraint decides
([s21a](../../references/blueprint/v1/s21a.md)). An explanation in the words of a child would need a model, and no text of a real child may reach one yet (R15).

## Options

1. A free text judged by a model. It follows any reasoning, costs money, can be wrong, and sends what a child wrote outside.
2. One number at the end. Code judges it, but a wrong number does not say where the difficulty is.
3. A short chain of questions. Each one has a whole number or a choice of a few words, and a smaller question follows a difficulty.

## Decision

- Option 3. A question is asked twice at most, the second time with help. Between the two, one smaller question when there is one: its answer shows where
  the difficulty is. After the second difficulty, a way to solve it, and the problem ends. So it always ends.
- "Which ingredient stops you?" is a choice. How the child thought is for somebody near them: the page invites them to tell it, and judges nothing.
- "I don't know" is an answer, never a mistake. What is not a whole number is refused before it counts.
- The place is computed from the answers, like the one of a lesson ([ADR 0019](0019-the-place-in-a-lesson-is-computed.md)). No row says "started" or "ended".
- `assessment.problem_answers` keeps a number or a word of the application. PostgreSQL refuses anything else, so no sentence of a child can enter.
- The answer names its problem, its run and its turn. When an adult changes where a lesson starts, an answer that was on its way is refused and not judged
  with the numbers of another problem. The former problem keeps its place.
- Two actions, `problem_get` and `problem_submit`, for the page and for assistants. `first_activity_get` stays: it gives the same problem for paper.

## Consequences

- These answers choose nothing yet, and no adult reads them before T13-e. The child reads that they are kept.
- Another way of thinking that gives the right number is right. A right number that was guessed is right too: one answer proves little.
- Who sends the same answer to the same question twice gets one observation. Two answers at the same moment: the first one counts.
- A problem with other steps needs another name, because the place is computed from the answers that are kept.
- Failure: with the database stopped, the page says that the problem cannot be shown.
- No teacher has read these questions, their order or the help (R4). The third case of the blueprint, a child who is stopped by the language, is not built.
- Rollback: previous commit. The table stays and nobody reads it. The page needs the new API.

## Revisit when

A teacher reads the chains, or R15 is decided and an explanation can be read by a model.
