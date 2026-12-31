# 0022: A teacher gives a tip with the strips only, and is not kept with the lesson

- Date: 2026-12-31
- State: Accepted
- Ticket: T06-e

## Context

A child chooses a written teacher ([ADR 0015](0015-a-child-chooses-a-written-teacher.md)), and then learns without them. The
plan wants the teacher in the session, and a session that keeps its teaching configuration once it has started
([s15](../../references/blueprint/v1/s15.md)). A lesson says "found without help"
([ADR 0020](0020-help-that-was-asked-is-kept-with-the-lesson.md)): a good tip read before the answer would make that false.

## Options

1. The teacher speaks at each step. Lively, and the words of help come before the child has tried.
2. A drawing only. Harmless, and the choice of the child changes nothing.
3. The drawing during the whole lesson, and one tip next to the strips, when the child is being helped already.

And for the session: keep the teacher in `tutor.sessions`, or read who is chosen now.

## Decision

- Option 3. Each teacher has one more written sentence, `looking`: a way to look at two strips. It is true for every question,
  gives no number and does not say which piece is longer. A test refuses a number or a side in it.
- The page reads `teacher_list`, and an assistant gets the same words with the rule to say them with the strips only. Nothing
  can force an assistant.
- The page says "You chose Pico.", not that Pico is there. A drawing is not somebody.
- The lesson does not keep the teacher. The page of the child says "You can change at any time", and a teacher changes no
  question, no help and no result today, so there is no teaching configuration to keep.
- The lesson does not depend on the teacher: it is complete before a choice, and when the list cannot be read.

## Consequences

- Nobody can know later which tip was read during a lesson.
- The two features stay apart: the page of the route puts them together.
- The tips were written by an agent. No teacher has read them (risk R4).
- Failure: without the list, no drawing and no tip, and no error message, because the child lost nothing that they need.
- Rollback: go back to the previous commit. No migration. The page and the server are delivered together: this page shows no
  teacher in front of the previous server, whose list has no `looking`.

## Revisit when

A teacher changes the help, the pace or the questions, or a model speaks for them: the session must then keep the version that it
started with.
