# 0025: The renderer prints our own page with the document that it receives

- Date: 2027-01-01
- State: Accepted
- Ticket: T07-b

## Context

[ADR 0024](0024-a-worksheet-and-its-key-are-two-answers.md) leaves the paper to the browser of each person, which may cut the
pages elsewhere. The plan asks for a file made by a separate process with Chromium, without network, scripts of a person or
files of the computer ([s16](../../references/blueprint/v1/s16.md)). A browser inside our network that opens addresses is a
known way to read what should stay hidden.

## Options

What the renderer prints:

1. HTML made by the API from its own template. A second drawing of the same sheet, that has to follow the first one.
2. An address of the application, with the session of the person. The renderer then holds their rights.
3. The built page of the application, held by the renderer, with the document put in the request.

When it prints: a job with a worker ([ADR 0016](0016-a-job-is-finished-by-its-last-claim.md)), or while the person waits.

## Decision

- Option 3. The renderer is `apps/web/renderer/`, in the package of the page and not in `services/`: it uses the same build,
  the same types and the same version of Chromium as the browser tests. The API sends which page, the language, the paper and
  the document. No address, no cookie, no right.
- Chromium asks for everything through one function, `answerTo`. It knows one page, the files of the build held in memory, and
  this document. Anything else has no answer. The origin is a name that cannot exist.
- The right is decided by the API before the renderer is called, with the same function as for the page.
- The network `render_net` has the API and the renderer only, and no way out. The container has no secret, no volume, no
  capability and cannot write outside `/tmp`. One new browser for each file.
- The person waits. A file took 0.2 to 0.3 seconds on the first computer, and a job would need a table, a worker and a page that follows it.
- Limits: two files at the same time, the next one is refused at once with 503. 13 seconds in the renderer, 15 in the API, 20 on
  the page. Nobody tries again alone. "Print" does not need the renderer and stays.
- No sheet, or letters that are missing: no file.

## Consequences

- One drawing. A change of the page changes the PDF, and four pictures of reference show it.
- The image is the one of Playwright, about 4 GB on the disk with all its browsers, shared with the browser tests. An image with
  Chromium only would be smaller. It is not done, because its packages would not be fixed by one digest.
- The sandbox of Chromium itself is off, as Docker does not allow it here. What Chromium reads is our own build and a document
  written by us. Before a document holds text from somebody else (T08, T12), this has to be looked at again.
- When six people ask at the same moment, four are refused. That is enough for a family and not for a class (T19). Keeping the
  file, the next part of T07, removes most of these requests.
- A new page to print needs a line in `site.ts`, one in `request.ts` and one in the module `exports`.

## Rollback

Go back to the previous commit, then `docker compose up --detach --wait --build --remove-orphans`. The browser prints as before.
Nothing is kept, and the database does not change.
