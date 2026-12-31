# 0011: An MCP client signs in through Keycloak and acts for one child

- Date: 2026-12-31
- State: Accepted
- Ticket: T03-b

## Context

An adult wants an application of their own, such as a chat client, to use the actions of Learniverse. MCP asks for OAuth:
the client finds the sign-in service alone, and the server accepts only tokens made for it. An action answers for one child,
while Keycloak knows adults only. Risk R6 asked what Keycloak 26.8.4 really does. Measured through `edge`: it ignores the
`resource` parameter but an audience can be fixed for a client, any loopback port is accepted, and an open registration of
clients would let anybody create one.

## Options

1. A key made on the page and pasted in the client. Simple, but a secret that lives long in a file, and not what MCP
   clients expect.
2. OAuth, and a token that is worth the adult, who names a child at each call. An argument would then be an identity.
3. OAuth, and the adult chooses on the page the one child that their assistants act for.

## Decision

- Option 3. `iam.assistants` holds one row for each adult: the child, and since when. PostgreSQL accepts a change from the
  adult session only, in their own space. Nothing is open at first.
- A token without a row is worth nobody, never the adult. A token made before the choice is refused, so opening another
  child or closing ends every access given before.
- One client is known in advance, `learniverse-assistant`: public, PKCE S256, back to a loopback address only. Registration
  stays closed. The person gives this name to their application.
- The password is asked for each token, by a sign-in flow without the memory of the browser. The server checks the signed time
  too. Otherwise a child in front of the browser of an adult could connect an assistant.
- `mcp` checks signature, issuer, audience, client, kind, dates and subject at each request. It has no secret of the sign-in
  service. No refresh token: the access lasts 12 hours, like a session of the browser.
- The official Python SDK carries the protocol, without session and with JSON answers: a restart of `mcp` cuts nobody.
- Both channels build a `Caller` and use the same dispatcher. A tool is the declaration of the catalog, copied at the start.
  An action that the tutor cannot call does not exist over MCP.
- `edge` opens the MCP address, its description, the description of the realm and the token address. The clients that Keycloak
  adds by itself are disabled: one of them accepted a password without any page.
- The pages of Keycloak may send a form to a loopback address. Without this, the browser blocks the return to the client.

## Consequences

- Failure: with the sign-in service or the database stopped, `mcp` answers 503 and "try again", not 401, so a client keeps its
  token. The page and the API do not need `mcp`.
- What an assistant reads leaves for the application that the adult chose, and maybe for its model provider. The page says it.
  `profile_get` gives a nickname only. Each new action must be judged with this exit in mind.
- One child at a time for one adult. The page of Keycloak does not say that an application is asking.
- A client on a web site, or on another computer than the browser, cannot sign in: its return address is not a loopback.
- A token says its second only: one made in the same second as the choice is refused, and signing in again works.
- Rollback: go back to the previous commit. Migration 0005 only adds a table that the previous release does not read. It was
  started on the new schema.

## Revisit when

A family needs two children at once, a client without a loopback address must be accepted, or an action writes something.
