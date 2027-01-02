# 0059: Only the words of a web page are kept, and the process that opens it takes them out

- Date: 2027-01-02
- State: Accepted
- Ticket: [T14-c2](../tickets/T14/T14-c2.md)

## Context

An address can lead to a page in HTML. It holds programs, trackers, menus and hidden texts around the lesson. Until now it was refused
([ADR 0058](0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md)). The service that reads PDFs has one place, and a booklet can hold it for 15 minutes.

## Options

1. Keep the page in HTML as a document, and have it read later by the extractor. What came is kept whole. But a file made by a stranger to run in a browser then
   stays in our database and can be downloaded, and a page that is asked again always differs, because of its trackers.
2. Ask the extractor while the address is open. Same isolation as a PDF, but a page waits behind a booklet, and the site is asked again each time it is busy.
3. Read it in the worker. Simple, but the worker has a way to the database.
4. Read it in the process that opened it, which already holds the page, has nothing to lose and lives for one address.

For the reading itself: a library that finds articles, such as trafilatura, or the parser of Python and rules that we can test. The library brings many others into
a service that has none today.

## Decision

- **Option 4, with the parser of Python.** The fetcher answers with `text/plain`: the title, then one heading or paragraph on each line. The HTML goes no further.
- **The words are a document** of type `text/plain`, examined like the file of a stranger: UTF-8, lines that are seen as they are, 1 MB at most. The table checks it too.
- **Nobody can send one.** A person sends photos and PDFs. So a text always comes from an address that is written beside it.
- **The worker lays it out on sheets** of 1,450 bytes, without the extractor. Two of them fit in what a lesson can take ([ADR 0048](0048-a-yes-is-for-one-page-and-its-words.md)).
  A paragraph is cut only when it is longer than a sheet. Over 150 sheets the reading is refused, and never shortened in silence.
- **A number is right, or missing.** `3` above `4` becomes `3/4`, `x²` stays `x²`. A formula that is not understood gives the words of its author, or `[…]`.
  Two numbers that only a style puts apart become `1 […] 2`: a public page drew its fractions this way, and the first version read `12`.
- **A page without words is refused** with `no_text`. It is never an empty document.

## Consequences

- What is left out is a judgement of rules: menus, headers, feet, forms, hidden parts, lists of links. Some of it will be wrong on some sites. An adult reads the
  lines before anything is done with them, and can leave one out.
- A page that builds its text with a program gives nothing. The adult prints it to a PDF.
- Pictures do not come, so an exercise about a drawing loses its drawing. The page says so above the text.
- The original cannot be looked at again here. Its address and its day are kept.
- Old refusals `web_page` stay in the list, and can now be tried again.

## Rollback

Go back to the previous commit. Migration 0036 stays. The previous release refuses a folder that holds such a document: that child's folder then says that it cannot be read,
until this release comes back. Nothing is lost.

## Revisit when

An adult often has to correct what came from a site, a page without its pictures is of no use to a family, or more than one address must be open at a time.
