# 0004: Run the checks in one offline, read-only container

- Date: 2026-12-31
- State: Accepted
- Ticket: T00-b

## Context

A host only has Git and Docker (stated, blueprint card [s19](../../references/blueprint/v1/s19.md)). Checks must give the same
result on Windows, macOS, Linux and CI. On the first machine, 33 Docker networks existed (measured) and the default address
pools were close to exhaustion (observed earlier on that machine).

## Options

1. Host scripts. Fast, but they need Python on each machine.
2. One container with the network off, the repository mounted read-only, and a second service allowed to write.

## Decision

Option 2. `checks` cannot modify the code it judges and creates no Docker network. `tools` has the same image and may write,
for formatting and one-off generation. Tools are installed from a lockfile with hashes, on an image pinned by digest.

Import rules are checked by our own small syntax tree reader instead of Import Linter: the main rule, "another module only
through its `public.py`", is direct to express there, and it covers vendor SDK placement and file names in the same report.

## Consequences

- The Git package of the image is not pinned: Debian removes old versions, and a pin would break later builds.
- In a linked Git worktree, the container cannot read the main repository. The check stops with the command that sends
  the file list from the host.
- Rollback: delete the services. No product code depends on them.

## Revisit when

The boundary checker needs more than about 300 lines in total, or a rule that Import Linter already provides.
