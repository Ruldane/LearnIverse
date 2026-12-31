# 0007: Sign-in goes through the API, sessions live in our database

- Date: 2026-12-31
- State: Accepted
- Ticket: T02-b

## Context

Card [s18](../../references/blueprint/v1/s18.md) asks for a backend for the frontend, an HttpOnly cookie, proof of origin,
expiry and rotation. Card [s19](../../references/blueprint/v1/s19.md) names Keycloak and asks for one public issuer that
containers recognise too (both stated). Expected use of a local installation: a family or a class, so a few requests a
second (assumed). Keycloak uses about 640 MB of memory and starts in 12 to 25 seconds (measured on the first computer).

## Options

1. No new component: passwords in our own table. Less memory, but we would write recovery, lockout and MCP authorization
   ourselves, for accounts that belong to children too.
2. Keycloak, tokens kept by the page. No session table, but any script in the page can steal a token.
3. Keycloak, code exchanged by the API, random cookie in the browser.

For the session: a signed cookie, or a row in PostgreSQL. A signed cookie cannot be ended before its date.

## Decision

- Option 3, with authorization code, PKCE S256, state and nonce. Sessions are rows: signing out or disabling an account
  works at the next request. The table holds the SHA-256 of the cookie, never the cookie.
- State, nonce and verifier are derived from one secret in a short-lived cookie. A stranger who starts a thousand
  sign-ins writes nothing in the database.
- 2 hours without use, 12 hours in any case, decided by the clock of PostgreSQL. A session changes value at each sign-in.
- A request that changes something must carry the exact `Origin` of `PUBLIC_URL`. This rule covers every route under
  `/api/v1`, so a new route cannot forget it.
- One issuer, two addresses. The browser uses `PUBLIC_URL/identity`, the API calls `http://identity:8080/identity`
  (`OIDC_INTERNAL_ORIGIN`). The API refuses a discovery document that names another issuer.
- `joserfc` verifies tokens and `httpx2` calls the service, about 130 lines. Authlib would bring its own session in a
  cookie, which this decision refuses.
- `edge` opens only the pages a person sees. Tokens, administration and other realms answer 404 from outside.
- `infra/identity/apply.sh` applies our settings after each start and keeps the accounts. The import of Keycloak was refused:
  it either ignores an existing realm or deletes it with its accounts.
- Only `openid` is asked for: no name, no email.

## Consequences

- Failure: Keycloak down. Open sessions continue, the page explains, sign-out ends our session first and says that the
  other half is missing. Nothing waits for Keycloak at start.
- Failure: a code sent twice after a timeout. Keycloak refuses the second use, and the person starts again.
- An account disabled in Keycloak only keeps its open session up to 12 hours. Set `iam.users.status` to end it at once.
- `PUBLIC_URL` is part of the identity of a person. Changing it after real accounts exist needs a migration of
  `iam.users.issuer`, otherwise everybody becomes someone new.
- Keycloak marks its cookies `Secure` on `127.0.0.1`. Chromium accepts them there. Safari is known to refuse them over
  HTTP, not tried here.
- The pages of Keycloak need inline scripts, so they have their own content policy. Our pages keep the strict one.
- Migration 0002 only adds tables. Rollback: the previous commit accepts a newer schema.

## Revisit when

The API runs on several hosts and one session query per request becomes measurable, or HTTPS arrives (T01-d and T23).
