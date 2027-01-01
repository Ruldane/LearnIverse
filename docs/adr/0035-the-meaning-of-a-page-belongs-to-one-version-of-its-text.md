# 0035: The meaning of a page belongs to one version of its text

- Date: 2027-01-01
- State: Accepted
- Ticket: [T10-c](../tickets/T10/T10-c.md)

## Context

The encoder of [ADR 0034](0034-a-local-model-chosen-by-measure.md) takes about 35 ms for a passage, so 0.7 s for a page of 120 lines and
close to two minutes for 150 pages. A question has to be answered at once. And a text changes: an adult corrects a line. A passage that was
made before can then show what somebody took away.

## Options

| | Read every page at each question | In the job that reads the document | In a job of its own |
|---|---|---|---|
| 450 pages of a child | Minutes | Fast | Fast |
| The text is there | At once | After the meaning too, two minutes later | At once |
| The encoder is down | No search | No text either | The words are still searched |
| After a correction | Right | Needs another way | The same job again, for one page |

## Decision

The last one. Each page in `search.pages` has a **version** of its text, and the **space** in which its passages were written, or nothing.

- **The database asks for the job.** The trigger that keeps the words of a page gives it a new version, erases its passages, and asks for
  the job `read_meaning` of that version, in the same transaction as the text. Pages read together share one version and one job.
- **The job writes only if the version is still there.** When an adult corrects the page meanwhile, the old job writes nothing and the next
  one does. So a passage that is found always belongs to the text of today.
- **The question names its space.** Only the pages of that space are compared. A new model makes the others wait, and mixes nothing.
- **A question repairs.** When pages of the child have no meaning and no job is waiting for them, the search asks for one. This is how the
  pages that were read before this release, the jobs that failed three times and a new model are handled. Nothing runs at the start.
- **Exact, without an index**, for the reason of [ADR 0033](0033-the-words-of-a-page-are-kept-in-the-same-transaction.md): the pages of the
  child are chosen first, then compared one by one.
- **Three pages at most, and never as an answer.** They come after those that hold the words, and the page says "Perhaps". No note is kept
  or shown: ADR 0034 measured that a note does not say that nothing answers.
- Two loops in the `worker`: a long document that waits for its meaning does not hold back the text of another one.
- The role of the worker gets two functions and still reads no table. `api` and `worker` reach the encoder on a network of their own, where
  there is nobody else and no way out.

## Consequences

The first question after this release, or after a change of model, finds by words only and says how many pages are waiting.
One correction reads one page again. Twenty corrections on a page make twenty short jobs.
A passage is 256 numbers of the page of a child. Text can be guessed from such numbers, so they have the rules of the text itself: the same
policy, the same family, and they go with the document.
Failure path: without the encoder, the question is answered by words and the page says so. A question waits three seconds at most for it.
Migration: 0024 adds two columns and one table, and replaces the two triggers. It reads no page, so it is short.
Rollback: previous commit. The triggers then ask for jobs that nobody takes: they wait and do no harm.

## Revisit when

A question takes more than one second on the pages of one child. Or the evaluation of T10-d shows that words and meaning have to be ranked
together.
