# 0024: A worksheet and its answer key are two answers of the server, printed by the browser

- Date: 2026-12-31
- State: Accepted
- Ticket: T07-a

## Context

A child has to be able to work on paper, and an adult to check it. An answer key that travels with the worksheet is read by the
child who looks at what the browser received ([s18](../../references/blueprint/v1/s18.md)). The blueprint asks for a file made
by a separate `renderer` with Chromium, and for exports that are kept ([s16](../../references/blueprint/v1/s16.md)).

## Options

For the key:

1. One document for both, the key hidden by a style or removed by the page.
2. Two addresses with two rights, and two types that cannot hold the same thing.

For the paper:

1. The page has print styles, and the browser of the person prints or saves a PDF.
2. A `renderer` process with Chromium makes the PDF, as a job, and the file is kept.

## Decision

- Two addresses. `GET /api/v1/worksheets/unit_fractions` for anybody who is signed in, and the same address with `/answers` for an
  adult only. The type of the worksheet has no field for a solution. The texts of the two are in separate files.
- The solutions are computed by `labs`, as in the lesson. Only the sentence around them is written.
- The page has two addresses too, `/print` and `/print/answers`. The first one never asks for the key.
- The browser prints, for now. The sheet is the same for everybody and holds nothing about the person, so there is nothing to
  keep and nothing to protect in a file. A process with Chromium is heavy, and needs its own limits.
- The paper is A4 or Letter. The address wins, then the country of the browser. Strips are 15 cm long on both.
- Nothing about the person is printed: two empty lines for the first name and the date.
- The sheet says on the paper that no teacher has reviewed it.
- The module `lessons` owns the worksheet, because it is a written lesson. `exports` starts with the first file that is kept.

## Consequences

- An adult who leaves the key open on the screen shows it. The key is another page, never a part of the worksheet.
- A key that is printed can be found by the child. That is the choice of the adult.
- The size and the number of pages are checked with Chromium only. Another browser may cut the pages elsewhere, and the person can
  change the margins. A file made by the server removes this difference: this is the next part of T07.
- An application connected through MCP cannot ask for the worksheet yet. It needs a new right, `export:read`, which comes with the
  file.
- A new text or a new number changes `version`, which is printed. Old versions are not kept.

## Rollback

Go back to the previous commit. The database does not change, and no file was kept.
