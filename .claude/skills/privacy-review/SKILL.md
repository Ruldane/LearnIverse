---
name: privacy-review
description: Use when a Learniverse change touches a child, a guardian note, voice, photos, sharing, export, logs, retention, consent, a model provider or any outgoing request.
---

# Privacy review

Follow the data, not the feature: where each field goes, who can stop it, when it disappears.

## Inputs

The ticket, blueprint card `s18`, the data card of the module, and the current provider terms opened today when data leaves.

## Steps

1. List each field that is read, stored, logged or sent, with its purpose. Remove every field without a purpose.
2. Mark each exit: provider, web search, export, class, sibling, log, trace, cache, backup.
3. For each exit, name the consent that allows it and the check that runs just before sending.
4. Revoke the consent while a job is running. Nothing more leaves, and the pending result is discarded.
5. Check that a guardian's confidential note reaches neither the child, nor a class export, nor an unrelated subject.
6. Delete the data, then look for it in search, caches, checkpoints, exports and restored backups.
7. Search logs and metrics for names, text, file names and signed addresses.

## Output

A table of fields and exits, the tests for revocation and isolation, the retention, and what stays unverified. Legal
compliance is never declared by an agent: name the question for a qualified person.

## Failure scenario

A provider is unavailable and the fallback would send the same photo to a second provider. Consent was given for the first
one only: stop and keep the draft.
