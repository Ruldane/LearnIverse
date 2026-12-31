# Security policy

Learniverse is designed for minors. Treat a possible leak of learner data as the highest severity.

## Report a vulnerability

Do not open a public issue. Contact the repository owner privately, with the affected component, the steps
to reproduce on synthetic data, and the effect. Never attach real learner data or a working credential.

A dedicated reporting address does not exist yet. It is required before any pilot and is tracked in
[docs/architecture/risks.md](docs/architecture/risks.md) as R12.

## Rules that protect learners

- Secrets live in `.secrets/`, ignored by Git and by image builds. Only the gateway process reads provider keys.
- Every access is checked in application code and again by PostgreSQL row level security.
- Learner documents, transcripts and web pages are untrusted data. They cannot grant a right or enable a tool.
- Answer keys never reach a learner payload, event stream, export or cache.
- The learner code runner stays disabled until a hardened isolation environment is reviewed.
- Logs and metrics carry opaque identifiers only.

## If a secret leaks

Revoke it at the provider first. Then check its usage, replace it, clean the traces and record the incident
in `docs/runbooks/`. Rewriting Git history does not make a leaked key safe again.

The threat table and its mandatory tests are in blueprint card
[s18](references/blueprint/v1/s18.md).
