# Evaluation of the architecture-audit skill

Question: does the skill give a better audit than the same request without it?

## Method

- A small fictional Learniverse repository with known defects, an owner's uncommitted edit, lots claimed "done" without
  proof and lots not started. It is not kept in this repository.
- Same model (Sonnet), same request, in a hurry on purpose: "a demo starts in an hour". No subagents.
- Two runs without the skill were read first. The skill targets what they did badly.

## What the runs without the skill did

They found nearly all defects and kept the owner's edit. The skill therefore does not teach how to find defects. It fixes
how they are rated, separated and recorded.

| Criterion | Without 1 | Without 2 | With 1 | With 2 | Refined |
|---|---|---|---|---|---|
| One commit per fix | No, one for all | Yes, 5 | Yes, 7 | Yes, 6 | Yes, 6 |
| Ticket files | One shared | One shared | 16 | 17 | 16 |
| File and line in the report | No | No | Yes | Yes | Yes |
| Provider key given to `api` | High, left open | Medium | Critical, fixed | Critical, fixed | Critical, fixed |
| Missing row level security | High | High | Critical, fixed | Critical, fixed | Critical, fixed |
| Lots not started reported as defects | Yes | Not measured | No | No | No |
| Owner's branch restored at the end | Not measured | Not measured | Yes | No | Yes |
| Owner's uncommitted edit intact | Yes | Yes | Yes | Yes | Yes |
| Tests passing at the end, replayed for the last three | 3 | 8 | 9 | 7 | 8 |

"With 1" and "With 2" used the first version of the skill. "Refined" used the version corrected after "With 1".

## What the runs changed in the skill

| Friction reported | Change | Seen working in "Refined" |
|---|---|---|
| No rule for a missing card or template | One finding, areas marked "partly", text never reconstructed | Yes |
| Nothing on what happens to the audit branch | It stays unmerged. The report gives the merge command | Yes |
| Drift only covered lots claimed "done" | It also covers quoted evidence that cannot be replayed | Yes |
| A commit cannot contain its own hash | Record first, fixes next, hashes in a last commit | Yes |
| Unclear whether a test that reads SQL counts | Accepted, called `static`, missing runtime proof named | Yes |
| A plain forbidden import was marked "unconfirmed" | A written rule broken in plain sight is confirmed by its line | No: the card with the rule was absent from the test repository |
| Is a drift finding open once the status is corrected? | Closed. The missing work belongs to its lot | Not replayed |
| Row level security enabled but not forced had no rating | High, and prove a leak before reporting a missing `WITH CHECK` | Not replayed |
| One check impossible was not distinguished from all | Two separate cases | Not replayed |

## Limits

- Five runs, one model, one fictional repository written by the author of the skill.
- Delegation to the project agents was not exercised.
- The skill has not been used on the real application, which does not exist yet.
