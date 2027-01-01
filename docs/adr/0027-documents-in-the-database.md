# 0027: The documents of a child are kept in PostgreSQL, without what a photo hides

- Date: 2027-01-01
- State: Accepted
- Ticket: T08-a

## Context

A family sends photos and PDFs. The plan keeps files in a private folder, with their digest in the database
([s07](../../references/blueprint/v1/s07.md)), and asks to check the real type, the size and the room before anything else
([s11](../../references/blueprint/v1/s11.md)). The worst defect is a document that another family, a brother or a sister can read, or
one that stays after it was erased. A photo of a telephone often holds the position of the home.

## Options

1. A folder that the API and later the worker share. The file has no rule of its own: each process must ask the database first. An
   erased row can leave its file behind, so a second task must look for them.
2. The file in the row of `content.documents`. The rule that hides the row hides the file, and one deletion removes both.
3. An object store: one more service, and the same questions as option 1.

## Decision

- Option 2, behind the port `Shelf`. A family keeps 300 MB and 200 documents at most, counted one after the other.
- One request sends one file as its body. No form, no name of the file: `leo-martin-page-4.jpg` says too much, and nothing needs it.
  The two requests of the plan, a reservation then the content, wait for a file that must be sent in several times.
- The type comes from the first bytes, and must be the one that was said. JPEG and PNG are walked part by part, without decoding.
  Only the parts that draw are kept: no place, date, device, text or small copy. The way up of a photo is written again, alone.
- A PDF is kept as it came. Its texts about itself, its scripts and its password wait for a process that has nothing to lose (T08-c).
- A document belongs to one child, and only adults read it. It can show a solution or a remark of a teacher. A child, so an
  assistant too, sees nothing until a later ticket decides what is shown. It is not an action of the catalog for this reason.
- A document is always downloaded, never opened by the browser as a page.
- The API holds a file in memory while it arrives: three at the same time, one for each person. 15 seconds of silence or 5 minutes
  in all end the request.

## Consequences

- The same file sent twice for one child is one document, so a lost answer is repaired by sending again.
- The backup of the database grows with the documents. 100 full families would be 30 GB: too much for this choice.
- An image that is well built can still fail to open. The process that decodes says so later, not this one.
- HEIC, the format of some telephones, is refused. The page says what to do (T08-b).
- Differs from the plan: no folder, no reservation, no state yet. Extraction brings the states.

## Rollback

Go back to the previous commit. Migration 0018 only adds a table that the previous release does not read. The documents wait in it.

## Revisit when

The documents weigh more than the rest of the database can afford to copy each night, a file must be larger than 50 MB, or the
application runs on more than one computer. The port `Shelf` is the only place that knows.
