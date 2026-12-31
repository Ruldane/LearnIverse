# 0021: What a child says about a wrong answer is kept as their word

- Date: 2026-12-31
- State: Accepted
- Ticket: T06-d

## Context

The plan asks for the reasoning of a child who takes 1/6 for more than 1/3, and forbids to conclude anything from one click
([s02](../../references/blueprint/v1/s02.md), [s14](../../references/blueprint/v1/s14.md)). An answer says which piece was
touched. It does not say why: 6 is bigger than 3, a guess, or a finger on the wrong strip.

## Options

1. Conclude from the answer. Nothing to ask, and a slip becomes a wrong idea that follows the child.
2. A free text or a voice. Rich, but no code can read it, and a child can write a name in it.
3. Four closed answers, or nothing.

## Decision

- Option 3: `bigger_number`, `guess`, `slip`, `other`. The same choice as in
  [ADR 0013](0013-a-brief-is-closed-choices.md), for the same reasons.
- Asked only when the same question comes back after a wrong answer. Not after "I don't know", which says it already.
- It has one effect: the first sentence of the help. The judged answer, the next question and the end are the same,
  whatever is said. So a child gains nothing by saying one rather than another.
- The page says that it is kept. Saying nothing is one touch, and keeps nothing.
- `assessment.explanations` has its own table: an attempt is never changed. Its link needs an answer of the same child, one
  answer has one explanation, and nobody changes it.
- `by_assistant` marks what an assistant sent. The description of the action tells it to send what the child said, never
  its own idea. Nothing can force it.

## Consequences

- Nothing here is a level, a difficulty or a misconception. A later reader (T13, or the view of an adult) must show it as "the
  child said", with the question, and never as a fact about the child.
- A child who touched by accident twice cannot take back what they said.
- The five lesson actions give one more field, `explanation`, with a default for answers that are already kept.
- The sentences were written by an agent. No teacher has read them (risk R4).
- Failure: with the database stopped, nothing is kept, and the page says where the lesson is.
- Rollback: go back to the previous commit. Migration 0015 adds a table that the previous release ignores. It was started on
  the new schema.

## Revisit when

An adult sees these words, a teacher reviews them, or another lesson needs other answers.
