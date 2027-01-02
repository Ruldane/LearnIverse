# Module map

State: ownership contract. A module folder is created by the first ticket that needs it.
Only the owner writes to its tables. Others use `public.py`, a typed port or an event.

| Module | Owns | Offers to others | First ticket |
|---|---|---|---|
| identity | Session, external identity, workspace, role, child open to assistants | Authenticated principal, access decision | T02 |
| learners | Profile, languages, preferences such as the place where a child works and the size of the letters, the microphone that an adult opens, grants, learning briefs | Minimal projection for one session | T02, T04 |
| teachers | Written teachers, who each child chose, later persona, allowed tools, libraries | Frozen configuration resolved by the server | T04 |
| curriculum | Jurisdictions, programs, expected skills | Dated alignment with its justification | T09 |
| sources | Registry, rights, versions, review, watch | Set of admissible versions, last look at each one | T09, T14 |
| ingest | Documents of a child, the text read in them, the pictures of their pages, and its corrections | Reference to validated content | T08 |
| retrieval | The words and the meaning of each page that was read, and the search in them. Later one ranking for both | Pages and lines of one child, for an adult | T10 |
| tutoring | Sessions, runs, orchestration, messages | Path state and events | T05, T06 |
| lessons | Objectives, blocks, versions, evidence | Validated document per role, first written problem, worksheet and answer key | T04, T06, T07 |
| assessment | Items, answers, rubrics, mastery | Observation and next action | T06 |
| labs | Activities and evaluators, and the conversations to rehearse, where nothing is right or wrong | The conversations of a language, and the three lines of a passage. Later a versioned capability catalog | T06, T16, T20 |
| media | The voice that reads a passage where the device has none, and the answer or the line that a child says. It keeps nothing. Later illustrations | A sound, through a port to the speaker. One of four answers, or one of three lines, through a port to the listener. Later a validated asset and its retention | T16 |
| exports | Printing and downloads | A file made once and kept for a day, through a port to the renderer | T07 |
| classrooms | Groups, review, assignment | Frozen copy per recipient | T19 |
| operations | Refused calls, quotas, jobs, audit, cost | Available budget, trace identifiers | T03, T05 |
| safeguarding | The alerts of children who are in danger, until the owner was told, and the two readers of what a child writes | "Danger", "sad" or nothing, about one sentence. An alert is read by the owner only | T12, T17 |
| marketplace | Public catalog and licenses | Publication manifest without private data | T24 |

Shared code outside modules: `kernel` (ids, clock, errors, auth context, events), `actions` (catalog,
dispatcher, approvals, projection), `ai` (gateway, context, policies, workflows, deep), `adapters`,
`transports`, `bootstrap` (the only place that assembles implementations).

Allowed imports: [dependency-rules.md](dependency-rules.md).
