---
name: small-diff-review
description: Use when a Learniverse slice is ready to be committed or merged, or when a diff mixes subjects, grows above 350 lines or adds an abstraction.
---

# Small diff review

Review the diff that exists, not the intention behind it.

## Inputs

`git diff` against the base commit, the ticket with its acceptance lines, the output of the checks.

## Steps

1. Read every changed line. For each file, say which acceptance line needs it. A file with no answer leaves the diff.
2. Look for a behavior change with no test, and a test that would still pass if the change were removed.
3. For each new class, port, wrapper or option, name its second use or its effect boundary. With neither, inline it.
4. Search for the same rule already written elsewhere.
5. Check the failure path: timeout, revoked right, repeated request, empty data.
6. Run `docker compose run --rm checks all` and keep the output.
7. Compare the status and docs with what the tests prove.

## Output

Findings ordered by effect on a user, each with `file:line`, the scenario and the fix. Then a verdict: accept, fix first,
or split, with the proposed cut.

## Failure scenario

The diff is good but holds two subjects. Ask for the split anyway: a rollback of one would remove the other.
