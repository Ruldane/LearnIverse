# 0026: A file is kept for its document, not for its person

- Date: 2027-01-01
- State: Accepted
- Ticket: T07-c

## Context

Each request for a PDF starts a browser, and two at the same time is the limit
([ADR 0025](0025-the-renderer-prints-our-own-page.md)). The plan asks to keep an export for each version and recipient, to use it
again while the rights are valid, and to erase after 24 hours what can be made again ([s16](../../references/blueprint/v1/s16.md),
[s18](../../references/blueprint/v1/s18.md)). Today the worksheet and its key are the same for everybody, and an adult reads
them without naming a family.

## Options

1. One file for each family, as in the plan. Thirty families make the same file thirty times.
2. One file for each document, found by the digest of all that is printed. Whoever may read the document has what is needed to find it.
3. Files on a disk or in an object store. There is none yet, and these files weigh about 30 kB.

## Decision

- Option 2, in PostgreSQL. `exports.files` holds a digest, the file, its date, and whether it is for adults only.
- The digest covers the page, the language, the paper and the whole document. A corrected text is another file, even when somebody
  forgot to change its version.
- The right is decided before the file is looked for, by the route, as before. PostgreSQL then hides a kept key from the session of
  a child: a second wall, for a route that would forget the first one.
- A file is given for one day, then made again. Nobody can change it, erase it before, or choose its date.
- If the file cannot be kept, the person receives it all the same.
- An application gets `worksheet_get`: the goal, the exercises without solution, and the address of our page. Not the file: it would
  be about 45,000 characters that a model cannot read. Never the key: an assistant acts for a child. The right is `lesson:read`,
  as for the first problem, because it reads a lesson and exports nothing.

## Consequences

- When thirty people ask for a file that nobody has, the first ones receive it and the others are refused. Once it is kept,
  all thirty received it in less than 0.2 seconds, with the renderer stopped too.
- A new drawing of the page appears in the PDF after a day at most. To see it now, erase the files: [worksheet](../design/worksheet.md).
- The table is for documents that we wrote. A file about one child needs the workspace and the child in its key, as in
  [database](../data/database.md). It comes with the first such document, not before.
- Differs from the plan: no recipient, no `worksheet_create`, `pdf_export` or `export_get` yet. Nothing is made on request.

## Rollback

Go back to the previous commit. Migration 0017 only adds a table that the previous release does not read. The files can be lost:
each one is made again.

## Revisit when

A document names a person, a file is larger than a few hundred kilobytes, or a whole class asks at the same moment (T19).
