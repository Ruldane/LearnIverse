# 0066: A child chooses how a lesson is seen, and nobody else learns it

- Date: 2027-01-02
- State: Accepted
- Ticket: [T15-e](../tickets/T15/T15-e.md)

## Context

The blueprint asks for letters that can be set, and for one action on a screen, with its number ([s15](../../references/blueprint/v1/s15.md)). It presents them as one more experience.
A child who needs larger letters can also like the harbour.

## Options

1. A fourth place, made for these children. They would lose the three others, and the name of the place would tell why they are there.
2. The settings of the browser. They exist, they still work, and a child of eight does not open them on each device.
3. Two choices at the top of the lesson, in every place, kept for the child.

## Decision

- **Option 3.** Three letters A that grow, then "One thing at a time". They are at the top, in the same order everywhere: a child who cannot read the page must find them.
- **The letters are the size of the page**: 100, 125 and 150 percent. Every length of the drawings follows them, so the pieces to touch grow too, and the zoom of the browser still adds to it.
- **The room is measured in letters.** The two columns of the harbour and of the workshop depend on the width of the lesson counted in letters. Larger letters give one column sooner.
- **One thing at a time is made of steps, not of less colour.** The question is read, then the pieces come. The accepted words come one after the other. What else can be done is behind "Something else".
- **Four things are never put away**: the way out, somebody to talk to, what to do when something looks wrong, and the sentence that says what adults can read.
- **Nothing of the lesson changes**: same questions, same judge, same help, same price of the help. The server does not know at which step a child is.
- **Only the child reads it**, as for the place ([ADR 0064](0064-the-place-of-a-child-is-theirs-alone.md)), and for a stronger reason: it can say something about how a child sees or reads.
  Nothing draws a conclusion from it. No adult page, no MCP tool and no prompt has it.
- **One row for both choices**, `learn.chosen_views`, with two closed values. The place stays in its own table: moving it would change something that works, for no result that a child sees.

## Consequences

- The page obeys at once, and the last wish is the one that is kept. When nobody knows if it is kept, the page says so.
- The lesson waits for this choice as it waits for the place. After five seconds without an answer, or with an answer that it does not understand, it is as usual.
- A question that was read stays read: a child who turns the choice off, then on, is at the second step.
- The other pages of a child keep their usual size. The size of the browser is for them.
- A page of this release with the previous API works: each visit starts as usual, and a choice says that it is not sure.

## Rollback

Go back to the previous commit. Migration 0040 adds a table that the previous release does not use.

## Revisit when

A child or a therapist tries it, an adult asks to set it for a child who cannot, or a third choice comes: then one table of preferences is better than three.
