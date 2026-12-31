# 0015: A child chooses a written teacher

- Date: 2026-12-31
- State: Accepted
- Ticket: T04-c

## Context

The plan says that a child learns with a teacher that they chose. No model is connected, and no session exists. A name and a
face could make a child believe that somebody is there.

## Options

1. A form where the adult makes a teacher: name, look, tone. It asks for texts, and nothing could follow them today.
2. A short list written in the application. The child chooses one.
3. Wait for the model.

## Decision

- Option 2, with three teachers: an eraser, a ruler and a pencil. Things and not people. The page says that they are
  drawings, and that no AI answers yet.
- Each one has one sentence, a way to start that is true for any problem. It does not know which problem the child received,
  so it cannot give it away, nor show what an adult said.
- The child chooses, in their own profile. `learn.chosen_teachers` holds one name for each child. The rules of the table open
  the row of the child of the session only: not the adult, not a brother or a sister.
- The names are in the code. The table accepts a short name only, and a name that the application does not know counts as no
  choice. A teacher can be removed without a migration.
- `teacher_list` gives the list and the choice, on both channels, with its own right `teacher:read`. The choice itself is a
  route of the page: the catalog refuses an action that writes, because nothing protects it yet (ADR 0010).
- Contracts are now written without references. A part used in a list appears where it is used.

## Consequences

- Failure: the page says that the teachers cannot be shown, and the problem stays. When the answer to a choice is lost, the
  page asks who is chosen and shows that.
- An application connected before this change must sign in again to see the new tool.
- An adult does not see on their page who was chosen. They can open the profile with the child.
- Rollback: go back to the previous commit. Migration 0009 adds a table that the previous release does not use. It was
  started on the new schema.

## Revisit when

A session keeps its configuration (T06): it will record the teacher that it started with. When a model speaks for a teacher,
its tone and limits need a version, as the plan says for `learn.teacher_versions`.
