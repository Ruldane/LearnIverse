# 0063: A place changes the gesture, and never who judges

- Date: 2027-01-02
- State: Accepted. [ADR 0064](0064-the-place-of-a-child-is-theirs-alone.md) keeps the place on the server, in the place of the address
- Ticket: [T15-a](../tickets/T15/T15-a.md)

## Context

The same lesson must be possible in places that are really different: another space, another gesture, another way through, another mark of progress
(blueprint s15). The server keeps where the child is and judges each answer ([ADR 0019](0019-the-place-in-a-lesson-is-computed.md)).

## Options

1. A lesson for each place, with its own questions. Each place would have its own memory and its own mistakes.
2. One lesson with a theme: other colours and another background. The blueprint refuses it, and a picture in gray shows why.
3. One lesson, and places that only change what the child does to answer.

## Decision

- **Option 3.** A place turns a gesture into `first`, `second` or `unsure`, and draws what the server says. It never compares two numbers.
- **The server does not know the place.** It is in the address of the page, `/learn?world=harbour`. An unknown name is the mat. Nothing is stored on the device.
- **The server tells one more number, `found`**: the questions found since the start of the lesson, with help or without. The boat needs it after a new visit, and a page that
  counts by itself would be wrong then.
- **Progress shows what was found, and never what was not.** No empty place on the boat, and a wrong answer takes nothing away.
- **No gesture answers by accident.** Two steps everywhere: take, then put. A pull counts only when it ends on the boat.
- **The words that help, the question and the moments between two questions are the same everywhere.** They are written once.

## Consequences

- A child can change place in the middle of a question. An adult reads the same answers, without the place.
- Each new place is a component that answers, its drawing and its styles. The rest is shared, and a repair counts for all.
- An MCP client gets `found` too, and can say it.
- The choice is lost when the child goes back to their sheet. T15-b keeps it.

## Rollback

Go back to the previous commit. Nothing is stored. An answer that the previous release kept has no `found`: it is read as 0.

## Revisit when

A place needs a question that the others cannot ask, or a place must be known to understand an answer.
