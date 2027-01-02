# 0060: When a page changed, the other version lies beside the one that is kept

- Date: 2027-01-02
- State: Accepted
- Ticket: [T14-d](../tickets/T14/T14-d.md)

## Context

A page of the web changes. An adult may have corrected the lines that came from it, and a lesson may rest on them. The server already keeps each question to an address,
and each document that came ([ADR 0058](0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md)). The page of the application showed two documents that nothing tied together.

## Options

1. The new version replaces the old one. The folder stays short. But corrections are lost, and what a lesson rested on changes without anybody seeing it.
2. The new version waits in a place of its own until an adult takes it. Nothing is mixed, but it is a second folder, with its own limits, rights and way to be forgotten.
3. Both are documents of the folder. What ties them is read from the addresses: no new table.

And to say what changed: a full comparison, which also tells what moved, and can take very long on a long page. Or the lines that one holds and the other does not.

## Decision

- **Option 3.** The other version is a document like the others. The adult keeps both, or erases one with the button that was already there.
- **Nothing is asked without a gesture.** "See if it has changed" is on the version of today only. It counts in the 50 addresses of the day, and the door must be open.
- **Nothing changed** is said with the day of the last look, and not with a second document.
- **The last answer says which version is the one of today.** A page can go back to what it was.
- **Two web pages are compared by their lines**, in the browser, with one look at each line. A line that only moved is not shown. Two files are not compared: the page says to open both.
- **The yes of a page does not pass to its other version.** It was given for other words ([ADR 0048](0048-a-yes-is-for-one-page-and-its-words.md)).

## Consequences

- A page that prints the time or a counter always gives another version. What changed shows that it is only that line.
- A PDF that the site makes again for each visitor is another version too, and nothing here can say that its words are the same.
- Once one version is erased, nothing says that there was another.
- The same page under two addresses is two pages here, until they give the same file.

## Rollback

Go back to the previous commit. Nothing changed in the database or in the routes.

## Revisit when

A family keeps many versions of a page, somebody wants to be told without asking, or the texts of two PDFs must be compared.
