# 0019: The place of a child in a lesson is computed from judged answers

- Date: 2026-12-31
- State: Accepted
- Ticket: T06-a

## Context

A child does a first lesson: compare one part of two equal wholes, such as 1/3 and 1/6. The plan asks for an exact
evaluator, a session that is found again, and no model (cards [s14](../../references/blueprint/v1/s14.md) and
[s16](../../references/blueprint/v1/s16.md)). A browser or an assistant can send anything. The page can be open twice.

## Options

1. The page knows the answers and sends a score. Simple, and anybody can write a score.
2. The server keeps the current question in the session and changes it after each answer. Two things to keep equal.
3. The server keeps the answers only. The next question is computed from them each time.

## Decision

- Option 3. `place_after(lesson, observations)` is a function without a database. It gives the question, whether help is
  shown, or the end. The same answers always lead to the same place.
- Code judges, in `labs`: whole numbers from 2 to 12, never two equal ones. The caller sends `first`, `second` or
  `unsure`.
- What is kept is an observation about one answer: right alone, right with help, wrong, not observed. "I don't know" is
  not a mistake. Nothing is said about the child, and no level is computed.
- The path: two strips, right three times in a row without help, then pizzas, right twice in a row without help. After a
  difficulty, the same question comes back with help, then another question. The order of the right sides makes the same
  button, or changing each time, never succeed. The lesson ends after 16 answers at most.
- `tutor.sessions` allows one open lesson for each child. Starting again gives the open one, in one statement.
- An answer names its lesson and its number. The row of the lesson is held while it is judged. A late answer, or the
  second of two pages, is refused with `question_changed` and never counts for another question.
- `assessment.attempts` can be added, never changed. Its link holds the child, so an answer cannot join the lesson of a
  brother.
- Three modules, as the map says: `tutoring` knows where the child is, `assessment` what was observed, `labs` what is
  right. The questions are in `lessons`.
- The three actions are open to an assistant of the adult, as the plan asks, with a new right, `practice:use`. An answer
  that came this way is marked `by_assistant`: an application can answer alone, so it proves less. The page tells the
  adult.

## Consequences

- Two choices can be guessed. Somebody who answers at random ends as `done` 9 times in 100, computed by a test. The two
  right answers in two contexts that the plan suggests gave 44 in 100 with two choices. `done` means "found without help
  here", never "acquired". A later review (T13) must confirm.
- The path and the sentences were written by an agent. No teacher has read them (risk R4), and they claim no program.
- A second lesson asks the same questions again.
- The questions, the path and the evaluator are version 1, written in each session. A change of them while a lesson is
  open would move the child: raise the version, and decide what happens to open lessons.
- An assistant learns what the child answered, and this can leave for its provider. Older accesses do not have the
  right.
- Failure: with the database stopped, nothing is judged, and the same request can be sent again.
- Rollback: go back to the previous commit. Migration 0013 adds two tables that the previous release ignores. It was
  started on the new schema.

## Revisit when

A model writes questions (T12), a second lesson exists, or an answer is a text that code cannot judge.
