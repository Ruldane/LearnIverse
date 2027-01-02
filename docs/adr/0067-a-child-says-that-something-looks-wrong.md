# 0067: A child says that something looks wrong, and the adults of the family read it

- Date: 2027-01-02
- State: Accepted
- Ticket: [T15-f](../tickets/T15/T15-f.md)

## Context

The blueprint keeps four actions within reach everywhere, and one of them is to report a problem ([s15](../../references/blueprint/v1/s15.md)). Until now, the page said "show it to an adult".
The adult then had a child's memory of a question that was gone. An AI can write a lesson, so a mistake in what a child reads is expected.

## Options

1. A field where the child writes. It tells the most, and it takes in anything: a name, an address, a secret that nobody watches.
2. The alert of a child who asks for help ([ADR 0049](0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md)). It goes to the owner, and never to the family: a wrong drawing would wake the owner,
   and a child in danger could believe that their family reads it.
3. Four closed sentences about the page, kept with the question, for the adults of the family.

## Decision

- **Option 3.** "What is written", "The drawing", "What the page says about my answer", "Something else". No word of a child is taken.
- **Two touches, and who reads is said between them.** The first touch opens a panel and sends nothing. A single touch would send something by accident, before the child knows who reads it.
- **The border with the alert is on the panel**: "Is it about you, and not about this page?", then "Talk to someone".
- **The server finds the question.** The page sends the number of the answer. The server plays the lesson again up to it, and keeps the two numbers. A question that did not come is refused.
- **What the page says about an answer is about that answer**, not about the question that waits behind it. At the end of a lesson, it is about the last one.
- **The family reads, the child adds.** An adult cannot write one, and nobody changes or erases one alone. It goes with the lesson.
- **The adult sees it before opening the lesson**, with a count, then which question and what. The page says that it is about the page and not about the child.
- **Nothing promises an answer.** The child reads that it is kept and can be read. Nobody is called, no e-mail leaves, and the lesson continues.
- **Not an MCP tool.** It is about what our page shows, and an application of somebody else must not speak for the child.

## Consequences

- An adult who finds a mistake in a lesson that they accepted can take it back. For a mistake in our own lesson, nothing tells the owner yet: the adult has to say it.
- Only the last five lessons are shown, as before. An older one is kept and is not shown.
- The same sentence twice for a question is one. Another visit can add another sentence.
- It is never counted as an answer, and it changes nothing of what comes next.
- A page of this release with the previous API says that it is not sure, and sends the child to an adult. The adult's page works without the new list.

## Rollback

Go back to the previous commit. Migration 0041 adds a table that the previous release does not use.

## Revisit when

An adult wants to answer, the owner wants the mistakes of our own lessons, or another page of a child needs the same button.
