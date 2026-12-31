# 0018: The database writes the history of a job, and a reader comes back by number

- Date: 2026-12-31
- State: Accepted
- Ticket: T05-c

## Context

Somebody waits for a job of a minute. Their connection is cut, the computer sleeps, they come back. They must see where the job
is, without a hole and without seeing the same thing twice. The invariant: the events of one job are numbered 1, 2, 3 without a
hole, in the order of what happened.

The losing timeline: one counter for all jobs gives 7 and 8 to two transactions, 8 is visible first, the reader comes back after
8 and never sees 7.

Inputs: a few families on one computer (stated), a few people who wait at the same time, jobs from some seconds to some minutes
(assumed). A job has at most 7 events: asked, three starts, two returns, one end (from the rules of
[ADR 0016](0016-a-job-is-finished-by-its-last-claim.md)).

## Options

1. The page asks for the state every few seconds. Nothing new, but it misses what happened between two questions.
2. The worker publishes on a channel (`LISTEN/NOTIFY` or a broker). Immediate, but a message sent during a cut is lost, so a
   table is needed all the same.
3. A table of events, and a stream that reads it again each second.

## Decision

- Option 3. A trigger on `ops.jobs` writes one event for each change of state or attempt, in the same transaction. No code can
  forget it, and a cancelled change leaves nothing.
- The number is the next one of this job. The change holds the row of the job, so two events never race.
- `GET /api/v1/jobs/{id}/events` sends the events as `text/event-stream`. `Last-Event-ID` gives the place to come back to. The
  end of the job ends the stream. When everything was seen, the answer is 204, after which a browser stops coming back.
- Each second, the stream asks again who is signed in and what they may see. Only the person who asked sees a job: same adult,
  same space, same child. For anybody else it does not exist. No database connection is kept between two questions.
- A stream lives one minute, then the browser comes back alone after a second. A reader who left is not kept for ever.
- An event holds a number, a state, an attempt, a code and a time. Nothing about the child or the work.

## Consequences

- A stop of the entry or of the network is repaired by the browser alone. **A stop of the API is not**: the entry answers 502 and
  the browser gives up. The page that follows a job must open the stream again after a wait. It then receives everything from the
  first event, and ignores the numbers that it already showed.
- News arrive up to a second late, and each reader costs two small questions a second. Not measured beyond 40 readers.
- The API stops after at most 3 seconds even when somebody follows a job. The browser then comes back.
- Closing the page does not stop the job. Nobody can cancel one yet.
- No page and no assistant uses this route yet, because nobody can ask for a job. `job_get` for the assistants comes with the
  first one, see [scope](../mcp/scope.md).
- The steps inside a work (reading, checking, drawing) are not told. The first real job says which ones it has.
- Rollback: go back to the previous commit. The trigger of migration 0012 keeps writing for the previous release, which was
  started on the new schema.

## Revisit when

More than a hundred people wait at the same time, or a second is too long for what is shown: then a notification wakes the
stream up, and the table stays what a reader comes back to.
