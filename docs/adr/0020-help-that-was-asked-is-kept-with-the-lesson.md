# 0020: Help that a child asked for is kept with the lesson

- Date: 2026-12-31
- State: Accepted
- Ticket: T06-c

## Context

[ADR 0019](0019-the-place-in-a-lesson-is-computed.md) computes the place of a child from their answers alone. Help came
only after a difficulty, so a child who wanted it had to be wrong or to say "I don't know" first. The plan names an action
for it, `hint_request` ([s08b](../../references/blueprint/v1/s08b.md)). Asking is not an answer, so it is nowhere in the
answers.

## Options

1. The page cuts the strips by itself. Nothing to store, and the answer then counts as found without help.
2. A row for each request, with its date. A history of requests about a child that nothing reads.
3. The number of the question, in the lesson.

## Decision

- Option 3. `tutor.sessions.help_turn` holds the last question for which help was asked. A new question has another number,
  so help never stays for the next one.
- `place_after(lesson, observations, help_turn)` stays without a database. A right answer after help is `assisted_correct`
  and another question comes. A wrong one brings the same question once more, with the strips.
- The lesson is held while help is given. An answer that arrives at the same moment knows whether the strips were there.
- `question.help_asked` tells the two kinds of help apart. Without it, the page would say "Not this one" to a child who
  only asked.
- No reason is asked. Which request led to an answer is read in the attempt, `helped`. A request without an answer leaves
  only its number.
- A lesson that has ended is never shown as waiting for an answer. `lesson_get` then gives no lesson, and the child can start
  again.

## Consequences

- The three older actions give one more field. An assistant that keeps an old description of the result may refuse it until it
  lists the tools again. The versions stay at 1: nothing was removed, and the only clients are ours and those of an adult
  who tests.
- An assistant can ask for help instead of the child. The strips then appear on the page. The answer counts as helped, so
  nothing better than the truth is recorded.
- A child who always asks for help ends with "enough for this time", never as `done`.
- Failure: with the database stopped, no help is shown, and the same request can be sent again.
- Rollback: the previous release starts on the new schema, but it reads a right answer after a request as a difficulty. In a
  browser, a child whose lesson had ended stayed in front of a question that takes no answer. So the way back is to remove
  `hint_request` from the catalog and its button, and to keep the reading of the answers.

## Revisit when

There are several levels of help, or an adult sees when help was asked.
