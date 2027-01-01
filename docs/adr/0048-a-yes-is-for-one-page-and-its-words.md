# 0048: A yes is for one page, its words, and who receives them

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-f](../tickets/T12/T12-f.md)

## Context

A page from school can help a model to use words that the child knows. It can also hold a first name, a school, a remark of a teacher. What is sent to a
provider cannot be called back (risk R15). [ADR 0044](0044-what-is-sent-has-no-place-for-a-child.md) kept pages out until an adult could decide.

## Options

| | One yes for the child, and code picks the pages by search | One yes for each page, with its text and its recipient |
|---|---|---|
| What the adult knows | That some pages can leave, not which ones | Every word that leaves |
| A name on a page | Leaves before anybody saw it | Seen before, and its line can be corrected or left out |
| Effort | One gesture, once | One gesture for each page |
| Useful for | Hundreds of pages | A few pages for one lesson |

## Decision

- **A yes holds the exact words that were on the screen and the name of the recipient.** When one of them changed meanwhile, the yes is refused.
- **Nothing leaves by default**, and the adult reads everything that leaves again, whole, before they ask for a lesson.
- **A yes ends** when an adult takes it back, when a line of the page is corrected, when the recipient is another one, or with the document.
- **It is checked when the work starts, before each order, and when the lesson is kept.** If a yes ended, nothing more leaves and that lesson is thrown away.
- **Four pages and 3,000 bytes at most for a child**, so that what an adult reads as leaving fits in one order.
- **The gateway refuses by itself** an order that is for another provider than itself: `only_for`.
- **A page never supports an explanation alone.** A program read it, and it can be wrong. A fact carries the idea.
- **Who agreed is kept**, unlike for a lesson ([ADR 0047](0047-an-adult-accepts-and-can-take-it-back.md)): a family can ask who let a page leave. No page shows it.
- **No assistant can say yes.** There is no action for it in the catalog.

## Consequences

A correction asks for a new yes, even for one letter. It is the price of "these words".
A lesson that is already written stays when its page is taken back. The adult can take the lesson back too.
Between the last check and the sending there are some milliseconds. What leaves in them cannot be called back, and the page says so about everything that left.
Migration: 0029 adds a table, a column and three functions, and gives two columns more to one. It reads no row, so it is short.
Failure path: the agreements cannot be read. The page then offers no request, and a job sends nothing.

## Revisit when

Families choose more than four pages for a lesson, or a provider that keeps nothing is chosen. The legal value of this yes is a question for a qualified person.
