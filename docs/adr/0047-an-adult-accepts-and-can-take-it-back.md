# 0047: An adult accepts a lesson, and can take it back

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-e](../tickets/T12/T12-e.md)

## Context

Code checks a draft, and a person says if it is true ([ADR 0043](0043-a-model-proposes-words-and-pairs-of-numbers.md)). The draft is hidden from the child
([ADR 0046](0046-a-draft-belongs-to-adults-until-one-accepts-it.md)). A child already has a lesson, written by us.

## Options for what the child does

| | The child chooses between both | The accepted one takes the place of the written one |
|---|---|---|
| For the child | One more choice, between two lessons on the same idea | The same gesture as today |
| For the adult | Accepting does not say what happens | Accepting is enough |

## Decision

- **The next lesson that the child starts is the accepted one.** One that is open ends as it began: its questions never change under the child.
- **An adult can take it back at any time.** PostgreSQL then hides it from the child at once, so a lesson in progress stops. The answers stay, and the
  adult still reads them.
- **A refusal is final.** Somebody who changes their mind asks for another draft. So a draft that was refused never comes back by a late click.
- **One draft at a time for a child.** Another one can be asked after a failure or a refusal, and an accepted one is first taken back.
- **The database decides what a child sees**, by a rule on the row: accepted, and theirs. It also refuses a second accepted one. The code above it does not have to remember it.
- **Who decided is not kept.** Two adults of one family may both decide, and nothing in the product needs the name.

## Consequences

The state of a lesson has a new part, `presentation`, null for the written lesson. Applications that do not know it still work.
The text stays in the language that was asked. The question follows the language of the page, so both can differ.
Failure path: the lesson cannot be read. The action is refused as for a lesson that changed, and the next start gives a lesson again.

## Revisit when

A child has several accepted lessons, on several skills.
