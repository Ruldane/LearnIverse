# 0033: The words of a page are kept in the same transaction as its text

- Date: 2027-01-01
- State: Accepted
- Ticket: [T10-a](../tickets/T10/T10-a.md)

## Context

An adult wants to find a page among those that were read for one child. Later, the tutor will need the same passages (T12).

Measured on this computer, on invented pages of 40 lines: making the words of a page takes 1.5 ms, so a question on 1,000 pages takes
1.5 s when nothing is kept. Stated: a family keeps 200 documents at most, a document has 150 pages at most, a query is stopped after 15 s.
Assumed: two or three school books as PDFs are usual, so 450 pages for one child.

A text changes: an adult corrects a line. Words that are kept apart can then be wrong, and show what somebody took away.

## Options

| | Make the words at each question | Keep them, made by a job | Keep them, made by the database |
|---|---|---|---|
| New component | None | A kind of job | One table and two triggers |
| 450 pages | About 0.7 s | Fast | 0.07 s at most, measured |
| 30,000 pages | Stopped by the limit | Fast | 0.4 s at most, measured |
| After a correction | Right | Wrong until the job is over | Right |
| If it fails | The question fails | Old words stay, and nobody knows | The correction is refused whole |

## Decision

The last one. `search.pages` has one row for each page that was read: its words, and nothing else. A trigger writes it in the transaction
that writes the text, and another one in the transaction that writes a correction. The lines that are shown come from the text itself.

- **One unit: the page.** All the words must be on the same page. It is easy to say, and it is what a person opens.
- **Three dictionaries together**, French, English and none, because nobody says in which language a page is. Accents are taken away on both
  sides. What stands together, such as `1/6` or `l'heure`, is searched as it stands.
- **Exact, without an index.** The rows of the child are chosen first, then compared one by one. The policy of the tables applies to the
  question itself: the function that reads is not a privileged one.
- **Two corrections at once** on one page wait for each other before the words are made again. Without that, one of them would be lost.
- The module `retrieval` owns the table. It reads the tables of `ingest` inside the database, and no code crosses the modules.

What is given up: a word cut at the end of a line, languages without spaces between words such as Chinese and Japanese, a word that was read
badly, and everything that needs the meaning. Words after the first 50,000 letters of one page are not kept.

## Consequences

Failure path: when the words cannot be made, the text is not written either and the job tries again. A question that is too long is stopped
after 15 s and the page says that there is no clear answer.
Migration: 0023 makes the words of the texts that are there already. Rollback: previous commit. The triggers stay and do no harm.
Measured with the role of the API and the policies on: the questions above, 179 MB for the words of 30,000 pages, and half a second more to
write the text of a document of 150 pages. So there is no index.
Proof: the tests of both triggers, of two corrections at the same moment, of a text that was there before, and of each person who is refused.

## Revisit when

A question takes more than one second on the pages of one child, in the time that the API logs. Or a language without spaces is supported.
