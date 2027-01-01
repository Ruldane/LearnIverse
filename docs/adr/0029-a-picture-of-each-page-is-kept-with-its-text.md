# 0029: A picture of each page of a PDF is made when it is read, and kept with its text

- Date: 2027-01-01
- State: Accepted
- Ticket: T08-e

## Context

An adult compares each line that was read with its strip of the page (T08-d). A photo is drawn by the browser. A PDF is not: the policy of
the page does not let the browser show it, and [ADR 0028](0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md) opens it in the
extractor only.

Measured on one computer with invented pages, 2000 points on the longest side, JPEG at 70: 155 kB for a printed page, 470 kB for a dense
scan, 1.1 MB for a dense scan in colour. About 0.1 second for each page, where reading a dense scan takes 3.6.

## Options

1. A library that draws PDF in the browser. Nothing to keep. But the file of a stranger is then opened by a large program in the page where
   the adult is signed in, on every telephone, and it must find the same places as Poppler.
2. Ask the extractor at each page that is turned. Nothing to keep. But the API, which knows a password of the database, joins the network
   of the extractor, sends up to 50 MB for one page, and waits while a booklet is being read.
3. Draw each page once, when it is read, and keep the picture.

## Decision

- Option 3. It gives up space: a document can take twice its weight, 50 MB more at most. Above, a page has its text only.
- JPEG, in colour, 2000 points on the longest side. WebP is a third to a half lighter for black text, but the application already knows how to check and clean a JPEG.
- The answer of the extractor is one line of JSON, then the pictures one after the other. The worker checks each of them like a photo that
  somebody sends, and takes away what is not the picture.
- `content.reading_pictures`, one row for each page, for the adults of the family. The worker writes through one function, before the text
  and in its transaction: after the text, nothing can be added.
- A page that cannot be drawn does not lose its text.

## Consequences

- The limit of the folder counts the documents and not the pictures: the space that is really used can be twice as large.
- A PDF that was read before has no picture. Its text and its corrections stay, and the page says what to do.
- The extractor and the worker change together. They are in one `compose.yaml`; a job taken in the middle of the update ends with
  `unreadable`.
- Measured on the worker with 49 MB of pictures in one answer: 0.2 second to check them, 280 MB of memory at the highest.
- A later step can give this picture to a model that sees (T12) without opening the PDF again.

## Rollback

Go back to the previous commit. Migration 0021 adds a table and a function that the previous release does not use.

## Revisit when

The pictures take more space than the documents (the query is in [documents](../data/documents.md#see-how-much-is-kept)), or adults say that
they cannot read a strip.
