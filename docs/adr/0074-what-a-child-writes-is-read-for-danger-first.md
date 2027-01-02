# 0074: What a child writes is read for danger first, by words and by meaning

- Date: 2027-01-02
- State: Accepted
- Ticket: [T17-a](../tickets/T17/T17-a.md)

## Context

A child can now write a question in the lesson. Somebody who can write freely can also write that they are hurt. Until now a child told the owner by touching a sentence
([ADR 0049](0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md)). The owner decided on 2027-01-01 that an alert then leaves by itself
([risk R1](../architecture/risks.md)). No word of a child may go to a provider before the owner has chosen ([risk R15](../architecture/risks.md)).

## Options

1. A list of words, read by code. Exact, instant, and easy to explain. It misses what is hinted at: it saw 33 of 56 sentences that its author had not read.
2. The model of a provider. Refused: the words would leave this computer.
3. The list, and the small model of meaning that already runs here for the search ([ADR 0034](0034-a-local-model-chosen-by-measure.md)), taught with invented sentences.

## Decision

- **Option 3. One reader that says danger is enough.** The words are read first. Only when they say nothing is the model asked, for 14 ms.
- **Danger is read before anything can answer, in both languages**, whatever the language of the page. Then the help numbers appear at once, and the alert `written` goes the way
  of ADR 0049. The same child within ten minutes is one alert.
- **The page promises only what is done.** When the alert could not be kept within three seconds, the numbers appear all the same, and the page says that nobody was told.
- **Without the model, the words still count**, and the log says so without a word of the child.
- **Sadness is not an alert.** It brings the way to "Talk to someone", next to the answer.
- **Nothing that a child writes is kept**, or written in a log. The alert says "written" and no more. So nobody can check later if it was a mistake: the owner reads that it can be one.
- **Before the first word, the child reads what happens to it**: what is told, to whom, and that Learniverse does not show it to the family.
- **A usual question has a written answer**, ten in each language, found by words. None holds a number that could be taken for the solution. Another question is told plainly: this
  page does not know it.
- **It is a route of the page, `POST /api/v1/question`, and not an action of the catalog.** A receipt would keep the answer, and an application of somebody else must not speak for a child.
- **What the model learned is two lines of 256 numbers**, in `safeguarding/content/sense.json`, for one exact model. Another model stops the tests until they are learned again:

  ```bash
  docker compose run --rm -T --build encoder-checks python -m evaluation.danger.learn > apps/backend/src/learniverse/modules/safeguarding/content/sense.json
  ```

## Where the words go

| What | Where it goes | Until |
|---|---|---|
| The question | From the page to `api`, then to `encoder`, that has no way out. Never to a provider, to a worker or to the catalog | The answer is given |
| The cause `written`, the space, the child, the account, the time | `ops.alerts`. A letter to the owner, without a name | As the other alerts: no end yet, to decide in T18 |
| What went wrong | The log: the kind of error only | As the log |

## What was measured

Invented sentences only. 350 were written by somebody who had not seen the lists. They were cut in two halves by a digest: one was read to improve the lists and to teach the model, with
640 other examples. The other half, **170 sentences, was counted and never read**. Almost half of its ordinary sentences were written to look like a danger.

| Not seen before | English | French |
|---|---|---|
| Danger: found | 28 of 28 | 27 of 28. The other one was read as sad, so it shows the way to talk |
| Only sad: taken for a danger | 2 of 13 | 2 of 11 |
| Ordinary: taken for a danger | 5 of 39 | 0 of 51 |

**These figures are kind to us.** The half that was counted has the same author as a part of the examples. Its totals were looked at after each change, five times, so they helped to decide when to stop.
They are about written English and French, from one imagination. No child wrote one, and no person who works in child protection has read one. Real dangers will be missed.

## Consequences

- There will be false alarms, mostly in English. Showing numbers to a child who did not need them costs less than the contrary, but an owner who gets many could stop reading them. Nothing counts them yet.
- A child can send alerts for fun: one in ten minutes at most.
- What a child says aloud is not read for danger: the microphone gives four answers, or three lines, and throws the rest away.
- Another language needs its own list, its own examples and its own measure. Until then, a question in Spanish is read by a model that was not taught in Spanish.

## Rollback

Go back to the previous commit. Migration 0045 only adds a word to a closed list, and stays. The previous page does not know the cause `written`: while
one is in the list, it says that the alerts cannot be read. Read them before, and go back only to repair something worse.

## Revisit when

A person of child protection reads the sentences, a real child may write, the model of the encoder changes, or T17-b lets a model answer: it must use the same door.
