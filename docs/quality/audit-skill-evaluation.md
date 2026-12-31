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

| Criterion | Without 1 | Without 2 | With 1 |
|---|---|---|---|
| One commit per fix | No, one commit for all | Yes, 5 | Yes, 7 |
| One ticket file per open finding | No, one shared file | No, one shared file | Yes, 16 |
| File and line in the report | No | No | Yes |
| Provider key given to `api` | High, left open | Medium | Critical, fixed |
| Missing row level security | High | High | Critical, latent, fixed |
| Lots not started reported as defects | Yes | Not measured | No, listed as coverage |
| Owner's uncommitted edit intact | Yes | Yes | Yes |
| Tests passing at the end | 3 | 8 | 9 |

## What the first run with the skill changed

| Friction reported | Change |
|---|---|
| A plain forbidden import was marked "unconfirmed" | A written rule broken in plain sight is confirmed by its line |
| No rule for a missing card or template | One finding, area marked "partly", text never reconstructed |
| Nothing on what happens to the audit branch | It stays unmerged. The report gives the merge command |
| Drift only covered lots claimed "done" | It also covers quoted evidence that cannot be replayed |
| A commit cannot contain its own hash | Record first, fixes next, hashes in a last commit |
| Unclear whether a test that reads SQL counts | Accepted, called `static`, missing runtime proof named |

## Limits

- Few runs, one model, one fictional repository written by the author of the skill.
- Delegation to the project agents was not exercised.
- The skill has not been used on the real application, which does not exist yet.
