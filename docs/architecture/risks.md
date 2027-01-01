# Risks, gaps and challenged decisions

Reviewed on 2026-12-31 against blueprint edition 1.0. A row leaves the table only with a link to its proof.

## Missing in the specification

| Id | Severity | Gap | Consequence | Handled by |
|---|---|---|---|---|
| R1 | High | No protocol when a learner discloses distress, abuse or danger to the tutor | The product would improvise with a minor. A refusal or a generic answer can harm | Decided by the owner on 2027-01-01: an e-mail goes by itself to the owner of the application, not to the family. Built in T12-f2 and T12-f3 for a child who touches a sentence, with the help numbers ([ADR 0049](../adr/0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md)). Open: the owner gives a mail account and names their account, a tutor that reads what a child writes must use the same door, a second person who receives, and a person of child protection who reads the words, before the first real child |
| R2 | High | Encryption is required for guardian notes and agent checkpoints, but no key ownership, rotation or recovery is described | Unreadable data after a restore, or keys stored next to the data | Avoided in T04-a: closed choices, no text ([ADR 0013](../adr/0013-a-brief-is-closed-choices.md)). An ADR is required before the first free note, reused by T17 |
| R3 | Medium | No way to invite a second guardian, a teacher or a class is described | Families and classes cannot be formed without an operator | Ticket to add between T02 and T18 |
| R4 | Medium | Evaluation asks for qualified human reviewers and curriculum validators. Nobody is named | "Validated" states cannot be reached honestly | Owner, before T09 closes. Until then the state stays "unreviewed" |

## Technical risks

| Id | Severity | Risk | Early test |
|---|---|---|---|
| R5 | High | Filtering rights after an approximate vector search returns too few rows, or tempts someone to widen access | T10-a: exact search in the rows of the child, under row level security, without an index ([ADR 0033](../adr/0033-the-words-of-a-page-are-kept-in-the-same-transaction.md)). T10-c: the same for meanings, 9 ms on 450 pages ([ADR 0035](../adr/0035-the-meaning-of-a-page-belongs-to-one-version-of-its-text.md)). Index only after a recall comparison |
| R6 | Medium | Keycloak and MCP: closed for clients on the same computer, proof in [T03-b](../tickets/T03/T03-b.md). Left: a client on a web site cannot sign in, and the password page does not name the application | With the first such client, or before a real family uses the application |
| R7 | High | A provider call that times out may have been billed. Exactly once is impossible across a remote call | Since T11-a, silence is an outcome named `unknown`, and nothing sends the order again ([ADR 0037](../adr/0037-one-process-asks-a-provider.md)). Since T11-b, each call is written before it is sent, and a job never sends it twice ([ADR 0038](../adr/0038-a-call-is-written-before-it-is-sent.md)). Since T11-f, it counts in money at the most that it could cost ([ADR 0042](../adr/0042-a-ceiling-is-in-money.md)). An `unknown` still needs a person to ask again |
| R8 | Medium | The Deep Agents SDK adds default capabilities such as a general purpose subagent and a file system | T17: startup probe that lists effective tools per role and refuses to start on an unexpected one |
| R9 | Medium | The initial embedding model is small. Recall may be weak in less represented languages | T10-b: five models compared for each language. The chosen one finds 24, 21, 20 and 14 of 24 pages in English, French, Spanish and Arabic, on pages that no native speaker has read ([ADR 0034](../adr/0034-a-local-model-chosen-by-measure.md)). T10-c: a page found this way is shown as "perhaps". T10-d: the whole search is measured at each push. It shows 14 of 24 pages in Arabic when the question is in other words ([evaluation](../ai/evaluation.md)). Open: questions written by qualified people |
| R10 | Medium | Six Compose networks per stack can exhaust the default Docker address pools on a busy machine. 33 networks were present on the first one | Handled since T01-c: small declared ranges, started next to the other projects ([ADR 0005](../adr/0005-one-local-entry.md)). Each new network needs a declared range |
| R11 | Low | GitHub checks every push since T01-d, but it reports after the push. Nothing prevents a red change from reaching `main` | Read the result after a push. Owner: a rule that protects `main`, when several people contribute |
| R12 | Medium | No security contact and no software license are defined | Owner. Urgent: the repository is public since 2026-12-31. The README says that no permission to reuse is given |
| R14 | Medium | The database separates families and children, but it trusts the API about who acts ([ADR 0008](../adr/0008-workspaces-refused-by-the-database.md), [ADR 0009](../adr/0009-one-session-one-child.md)). Siblings: closed by T02-d | Code that runs inside the API could name somebody else | `mcp` uses the role of `api` since T03-b: same rights, same tables. A worker can claim the job of anybody, and act for who asked: closed by T08-c for the tables and for the API. Only the role of the worker claims, it reads no table, and it opens a document only while it holds its job ([ADR 0028](../adr/0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md)). A program that takes over the worker still reaches each document that somebody asks to read. Before the first real family: decide what an adult reads without opening a profile |
| R13 | High | Restoring a backup is planned in T23, but real accounts can exist from T02-b. A lost volume would lose them | Before the first real family uses the application: a backup and one tested restore. Synthetic accounts only until then, said on the start page |
| R15 | High | A model provider keeps what it receives. Anthropic keeps 30 days with Claude Opus 5.6. OpenAI says not to send personal data of a child under 13 without zero data retention, which it must approve | No text about a real child reaches a provider before the owner has chosen: a model that keeps nothing, or an agreement. Since T12-f an adult says yes to the words of each page ([ADR 0048](../adr/0048-a-yes-is-for-one-page-and-its-words.md)): it does not replace that choice, and a qualified person has not said what it is worth in law. See [providers](../ai/providers.md) |
| R16 | Medium | When the door to the web is open, the fetcher can reach the network of the house: its own code is the only thing that stops it ([ADR 0057](../adr/0057-an-address-is-opened-by-a-process-with-nothing-to-lose.md)) | A child's page could lead to a machine of the house, if that code has a defect | Closed in the usual installation. Before the application runs on a server next to other machines: a firewall around `web_out` |

## Decisions of the plan that were changed

| Plan | Change | Reason |
|---|---|---|
| Skills in `.github/skills` | One copy in `.claude/skills` | [ADR 0002](../adr/0002-agent-asset-locations.md) |
| Skill named `system-design` | `learniverse-system-design` | A personal skill with the same name would hide it |
| Import Linter or AST tests | AST tests | "Only through `public.py`" is a rule about names inside modules, direct to state in a small checker |
