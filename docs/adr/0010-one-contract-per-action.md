# 0010: An action enters the catalog only when all it declares is enforced

- Date: 2026-12-31
- State: Accepted
- Ticket: T03-a

## Context

The page, an MCP client and the tutor must get the same effects and the same refusals (stated, card
[s08b](../../references/blueprint/v1/s08b.md)). The blueprint lists twelve things that an action declares. Today the product
can enforce rights, the input and the result. Consent, budget, approval, jobs and audit are not written.

## Options

1. One rule per channel, close to its route. Quick for one action, and the channels drift apart.
2. The whole dispatcher of the blueprint now. Five protections would be written without any action to test them.
3. The whole declaration now, and a catalog that refuses an action whose protection does not exist yet.

## Decision

- Option 3. `actions/catalog.py` holds the declaration, `actions/dispatcher.py` the only way in. No field has a default value.
- The table `ENFORCED` says what the dispatcher guarantees. An action that asks for more stops the process at its start.
  The ticket that writes a protection widens the table and adds its test.
- Order: the name, the right, the input, the action, the result. A caller without the right learns nothing about the input.
- `Caller` holds the `Actor` of the session and the scopes. A channel builds it. Arguments are never an identity: an
  unknown field is refused, `actor_id` and `profile_id` included.
- The input goes through JSON, so that an identifier or a date is read the same way on every channel.
- A refusal has a stable code and names a field only when the contract knows it. It never repeats what was sent.
- The result is checked again before it leaves. A field too many is a defect, not a detail: it could be an answer key.
- The contract of each action is recorded in `contracts/actions/`. A test compares it with the code.
- `profile_get` takes nothing and returns the nickname only. The session says which child. An adult without an open profile
  is refused, because this action answers "who is learning now".

## Consequences

- Failure: a stopped database gives `Unavailable`, not a refusal, so that a channel can say "try again".
- No process uses the catalog before T03-b. The page still reads `/api/v1/me`, and no table changes.
- An alias is text written by a person. It is marked as data in the contract. Sending it to a model provider needs the
  consent check of T11 and T12.
- Differs from the blueprint: the right is checked before the input is read, not after.
- Rollback: go back to the previous commit.

## Revisit when

An action needs its arguments to decide the right, for example a document shared by one person. The first one comes with
T08.
