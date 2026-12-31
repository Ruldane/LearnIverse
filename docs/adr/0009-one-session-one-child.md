# 0009: A browser session belongs to the adult or to one child

- Date: 2026-12-31
- State: Accepted
- Ticket: T02-d

## Context

Children have no account of their own (R3), so they use the browser where an adult signed in. A workspace filter alone lets
siblings read each other (stated, card [s07](../../references/blueprint/v1/s07.md)). Tried on the real application: the
sign-in service remembers the adult for hours and signs them in again without any password.

## Options

1. The page sends the profile with each request. A child changes one identifier and reads a sibling.
2. The server keeps the profile in the session, and the adult can change it freely. The child can too.
3. The session is given to one child until the password of the adult is typed again.
4. An account per child. The strongest wall, but it needs names, passwords and consents that no ticket has designed.

## Decision

- Option 3. Opening a profile replaces the session: a new random value, the same end, and `profile_id`. The session of the
  adult stops working. `learniverse_app` has no right to change the profile of a session.
- PostgreSQL gets the child with the person and the workspace: `app.profile_id`, read by `iam.acting_profile()`. A table that
  holds the work of a child compares both. Without a profile, nobody reads that work, not even the adult.
- `Actor` in the kernel carries the three values together, so a query cannot forget the child alone.
- Every sign-in asks for the password (`prompt=login`). A child can remove that word from the address, so the API also refuses
  an ID token whose password was typed more than 30 seconds before (`auth_time`, signed by the service).
- The account actions of the sign-in service are switched off. For five minutes they need no password: from a profile, a
  child could open the page that adds a second factor to the account of the adult.
- A profile is a nickname and nothing else. Two children of one family cannot have the same one, whatever the capitals.
- Opening a profile is a form: the page starts again and keeps nothing. "Back" also asks the server again.

## Consequences

- Between two profiles, the password is typed once more. It is the price of a shared browser.
- Limit: the adult reads the work of a child by opening the profile. A child has nothing secret from the adult, and must be
  told so when content exists. Reading without opening comes with explicit rights, T04.
- Limit: a child who knows the password is the adult. A tab that already showed the list keeps showing the nicknames.
- Limit: within 30 seconds after the password, a child who changes the address by hand could still pass.
- Limit of ADR 0008 kept: PostgreSQL trusts the API about who acts.
- Failure: a profile out of reach stays the session of a child, with nothing to see. It never becomes the one of the adult.
- Rollback: the previous release does not know profiles and would take a child for the adult. End these sessions first:

```bash
docker compose exec postgres psql --dbname learniverse --command "DELETE FROM iam.sessions WHERE profile_id IS NOT NULL"
```

## Revisit when

A child gets an own account or an own device, or an adult must read work without opening the profile (T04).
