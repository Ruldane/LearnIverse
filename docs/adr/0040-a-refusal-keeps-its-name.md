# 0040: A refusal keeps its name, whatever its form

- Date: 2027-01-01
- State: Accepted
- Ticket: [T11-d](../tickets/T11/T11-d.md)

## Context

OpenAI can refuse in four forms: a part of the answer, an answer cut by its content filter, an error 400 or 403 with a code, or an answer that
`failed`. It uses 429 for too many requests and also for an account without credit. The number of an error is not enough to name what happened.

## Options

| | By the number of the error | By its code, then its number |
|---|---|---|
| A refusal with the number 400 | `not_accepted`: somebody could ask elsewhere | `refused` |
| No credit | `busy`: the jobs try for days | `not_allowed`: somebody looks |
| A code that appears tomorrow | Nothing to do | Falls back on the number |

## Decision

**The code first.** The codes of a refusal and of a limit of spending are two short lists in the adapter.

- **A refusal by an error has zero token.** Nothing says that it is paid, and it has no count. To be compared with a bill if a key is ever used.
- **`failed` is `unknown`**, even for a refusal: a model may have worked, and no count is certain. Nobody tries again, which is what matters.
- **Cut by the content filter is `refused`**, not `incomplete`: a higher ceiling would not help.
- **503 is `busy` only with the code of a model without room.** Another 503 may come after some work.
- **Responses, with `store` false.** By default OpenAI keeps an answer for at least 30 days so that it can be read again.
- **The strict form is made by the library**, by a function that it does not publish. Writing it again would be 150 lines to follow. It is called on a
  copy, because it changes what it receives, and one test fails if an update moves it. What the documentation says is not supported is then refused here.
- **The variables that choose who pays stop the process.** The library reads the organization and the project in the environment, with no way to say no.

The other habits are turned off as in [ADR 0039](0039-the-habits-of-a-library-are-turned-off.md).

## Consequences

OpenAI says not to send personal data of a child under 13 without zero data retention, which it must first approve. `store` false is not that: the logs
against abuse stay up to 30 days. So this provider cannot receive a text about a real child before the owner has that agreement (R15).
Without a key, this adapter stays compared with documents only.
Failure path: the table of [providers](../ai/providers.md). Migration: none. Rollback: previous commit.

## Revisit when

The owner wants to use OpenAI, or a third provider arrives.
