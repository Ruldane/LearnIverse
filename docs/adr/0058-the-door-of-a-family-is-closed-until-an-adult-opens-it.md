# 0058: The door of a family is closed until an adult opens it, and a document says where it comes from

- Date: 2027-01-02
- State: Accepted
- Ticket: [T14-b](../tickets/T14/T14-b.md)

## Context

A service can open an address since [ADR 0057](0057-an-address-is-opened-by-a-process-with-nothing-to-lose.md). Somebody must decide for a family, and what comes in must not be taken for a page
from school. The plan names three policies: closed, enriched, exploration (blueprint s02). Only one thing can leave today: an address that an adult gives.

## Options

1. A setting of the installation only. Simple, but one family decides for another.
2. A yes for each address, like a page that leaves with a lesson ([ADR 0048](0048-a-yes-is-for-one-page-and-its-words.md)). But the adult types the address themselves: giving it is the yes.
3. A door for each family, closed at first, that any adult of the family opens and closes.

And to remember the choice: a column that changes, with a journal beside it, or a list of choices that never change.

## Decision

- **Option 3.** Two states today, `closed` and `given`: the addresses that an adult gives. A search on the web will be another state, with another question (T14-f).
  A door that is open today will therefore not let a search leave tomorrow.
- **The choices are a list** in `content.web_choices`. Nobody changes or erases one. The last line is the door, the others say who and when.
  The page says "you" or "another adult", never a name.
- **The installation keeps its own door.** Both must be open. The adult reads which one is closed, because only one of them is theirs.
- **The door is read three times**: when the adult asks, just before the address leaves, and when the file is kept. Closed meanwhile, the file is thrown away.
- **What comes is examined like a file that an adult sends**: same types, same limits, same photo without its place and its date. The worker writes it with a
  function, in the transaction that ends its job. Its role still reads no table.
- **The document says where it comes from**: the address that was given, the one that answered, and when. This cannot be erased alone, and it goes with the document.
- **The same address is one question while it waits.** Asked again later, it is another one. 50 a day for a family.
- **No assistant can give an address or open the door.** There is no action for it in the catalog, like for the other documents.

## Consequences

- Of a web page, only the words are kept since [ADR 0059](0059-only-the-words-of-a-web-page-are-kept.md). It was refused before.
- An address can say something about a person. It is as private as a document: for the adults of the family, and never in a log. The site and the service
  that looks up names learn it, and nothing can take that back.
- Public does not mean free to use. The document is for this family, like a book that they photograph. It never joins the registry of sources, and nothing is
  sent to a provider without the yes of ADR 0048.
- Two addresses can lead to the same file: one document, with two lines that say where it comes from.
- An address that failed stays until an adult takes it out of the list, or with the child.
- Forgetting a failed address makes room in the 50 of the day. The limit protects sites from a mistake, not from somebody who insists.

## Rollback

Go back to the previous commit. Migration 0035 adds two tables, three functions and rules. The previous release never reads them, and its worker leaves these jobs alone.

## Revisit when

A search on the web arrives (T14-f), a family asks for a door for each child, or an adult gives more than 50 addresses a day for a good reason.
