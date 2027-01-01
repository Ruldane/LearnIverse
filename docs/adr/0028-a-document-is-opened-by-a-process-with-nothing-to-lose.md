# 0028: A document is opened by a process with nothing to lose, and a worker writes what it says

- Date: 2027-01-01
- State: Accepted
- Ticket: T08-c

## Context

Opening a PDF or a picture that somebody sent is the most dangerous thing that this application does: the programs that read these files
are large, old and written in C and C++. The same step is slow: 0.5 second for a printed page, 2.7 for a dense one (measured on one
computer), up to minutes for a scanned booklet. And no worker runs yet, because it would have the rights of the API (risk R14).

Inputs: a few families on one computer (stated), a few pages each evening, one reading at a time is enough (assumed).

## Options

1. Read inside the API or the worker. No new service, but a file that takes over its reader gets the password of the database.
2. A worker that starts a new container for each document. The best isolation, but it needs the control of Docker, which is more power
   than everything else here has together.
3. A worker with its own role, and an `extractor` service without secret, database or way out, which opens each document in a new
   process with limits.
4. A service of somebody else. Better with handwriting, but the pages of a child leave the computer, and it has a price.

## Decision

- Option 3, like the renderer ([ADR 0025](0025-the-renderer-prints-our-own-page.md)). Tesseract with the French and English packs, and
  Poppler, both from the stable Debian of the image. Pillow turns and reduces the pictures.
- One reading at a time. A new process, one gigabyte at most for each program, a folder in memory that is erased, 15 minutes in all.
  When the worker stops waiting, the reading stops.
- The pages of a PDF that hold text are not recognised again. A page with fewer than 25 words and a large picture is: it is a scan with
  a footer.
- The unit is a line, with its place between 0 and 1. A line can be shown next to the original and corrected alone (T08-d).
- `learniverse_worker` has no right on any table. It has the four functions that move a job, one that gives the document of the job that
  it holds, and one that writes the text of the job that it finishes in the same transaction. The API loses the right to claim,
  renew, finish and give up a job. It keeps the right to ask.
- An adult asks for each document. A reading is a row of `content.readings`, and is the target of its job. A failed one stays and a new
  one is made, so the corrections of T08-d have one version of the text to refer to.
- What the extractor answers is checked like what a stranger sends: size, number of lines, places, characters.

## Consequences

- The score of Tesseract does not say what is right: a fraction written one number above the other was read as `=` with a score of 94.
  Nothing read here may be used in a lesson before an adult has seen it.
- A file that takes over the extractor could stay there until it restarts and change the next readings. It could not reach the base, a
  secret or a network, and the worker would see only text. Option 2 or a small virtual machine would close this.
- Tesseract alone reads nothing on a page with the shadow of a hand. The picture is first divided by its own paper, which keeps the
  accents that a black and white threshold loses (6 lines out of 6, against 3).
- The way up of a page is guessed from its words. With one line, the guess was wrong: the adult turns the page before.
- One long booklet makes everybody wait, 15 minutes at most.
- **An existing installation needs the new password and the new role before the migration**, which refuses to start and says it:
  [how](../data/database.md#after-an-update-that-adds-a-role).
- Differs from the plan: no language for each line, and the text is in one row, not in `content.versions`.

## Rollback

Go back to the previous commit. Migration 0019 adds a table and functions, and takes four rights from the API that the previous release
never uses. The worker and the extractor are then stopped with `docker compose up --remove-orphans`.

## Revisit when

The oldest waiting reading is regularly older than five minutes, adults correct more than one line in five, or the application receives
documents from people that the operator does not know.
