# Roadmap

Source: blueprint card [s22](../../references/blueprint/v1/s22.md), which holds the full text of each lot.
Progress is in [status.md](../status.md), not here.

| Lot | Depends on | Result to prove |
|---|---|---|
| T00 | none | Contract, skills, navigation, size limit, boundary tests. A 401 line file is refused |
| T01 | T00 | Docker bootstrap, health page and endpoint. Starts with no Node or Python on the host |
| T02 | T01 | PostgreSQL, migrations, OIDC, workspaces. Two workspaces are isolated |
| T03 | T02 | Catalog, dispatcher, `profile_get`. Same result over HTTP, internal call and MCP |
| T04 | T03 | Profiles, teacher, learning brief. Two profiles get two different first activities |
| T05 | T03 | Jobs, resume, SSE. A stopped worker finishes the operation exactly once |
| T06 | T04, T05 | First fractions session on fixtures, without any external model |
| T07 | T06 | A4 and Letter worksheet, separate answer key |
| T08 | T03, T05 | Photo, PDF, OCR, concurrent correction |
| T09 | T02 | Source registry, rights, three pilot programs |
| T10 | T08, T09 | Local embeddings, hybrid search. Measured recall, zero cross access |
| T11 | T03, T05 | Gateway, separate keys, Anthropic and OpenAI |
| T12 | T06, T07, T10, T11 | Context compiler, validated generation. Cut in [ten tickets](T12/README.md) |
| T13 | T12 | Skill memory, brief revisions, differentiation. Cut in [six tickets](T13/README.md) |
| T14 | T10, T11 | Web research, URL import, source watch. Cut in [seven tickets](T14/README.md) |
| T15 | T12 | Distinct learning universes. Cut in [five tickets](T15/README.md) |
| T16 | T13, T15 | Speech input and output |
| T17 | T12, T13, T14 | Deep Agent with budgets, delegation and checkpoints |
| T18 | T07, T13 | Family space |
| T19 | T07, T12 | Classroom |
| T20 | T15 | More labs |
| T21 | T08, T12 | Office, audio, video and data files |
| T22 | T09, T14 | More regions and languages |
| T23 | T16 to T22 | Full pilot, restore, audit, accessibility, load |
| T24 | T23 | Marketplace |
| T25 | T24 | Installation guide, `docs/INSTALL.md`. A person who never saw the project installs, sets up, updates, saves and restores it with this page alone |

T25 is not in the blueprint. The owner asked for it on 2027-01-01, for when the project is finished. Until then: [fresh clone](../runbooks/fresh-clone.md).

Milestones: T00 to T07 is the first demonstrable product, without any provider key. T00 to T13 adds
personalized lessons from the learner's own documents.
