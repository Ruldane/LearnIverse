# Database

Why it is built this way: [ADR 0006](../adr/0006-database-roles-and-migrations.md) for the roles,
[ADR 0008](../adr/0008-workspaces-refused-by-the-database.md) for the workspaces,
[ADR 0009](../adr/0009-one-session-one-child.md) for the children, [ADR 0012](../adr/0012-refusals-are-counted.md) for the refusals,
[ADR 0013](../adr/0013-a-brief-is-closed-choices.md) for what adults say,
[ADR 0016](../adr/0016-a-job-is-finished-by-its-last-claim.md) for the jobs, [ADR 0017](../adr/0017-one-request-one-effect.md) for
the receipts, [ADR 0018](../adr/0018-the-history-of-a-job.md) for the history of a job,
[ADR 0019](../adr/0019-the-place-in-a-lesson-is-computed.md) for the lessons,
[ADR 0027](../adr/0027-documents-in-the-database.md) for the documents,
[ADR 0028](../adr/0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md) for the worker,
[ADR 0038](../adr/0038-a-call-is-written-before-it-is-sent.md) for the calls to a model.

| Database | Owner | Holds |
|---|---|---|
| `learniverse` | `learniverse_owner` | The application |
| `identity` | `learniverse_identity` | The sign-in service. Its tables belong to Keycloak |

| Role | Used by | Can | Cannot |
|---|---|---|---|
| `postgres` | The operator, inside the container | Everything | Sign in from a service: none has its password |
| `learniverse_owner` | `migrate` | Change the structure | Open `identity`, bypass row security |
| `learniverse_app` | `api`, `mcp` | What a migration grants by name | Create, own or alter anything, open `identity` |
| `learniverse_worker` | `worker` | Call sixteen functions: two that take an alert and say that it left, four that move a job, two that write a call to a model and count its tokens, three that open the document, the pages or the lesson to write of the job it holds, four that write its pictures, its text, its meaning and its lesson | Read or change any table, ask for a job, open `identity` |
| `learniverse_identity` | `identity` | Everything in `identity` | Open `learniverse` |

| Table | Owner module | Readers | Retention |
|---|---|---|---|
| `ops.alembic_version` | operations | `api`, for `/health/ready` | One row, no personal data |
| `ops.refusals` | operations | The operator. `api` and `mcp` can only add | 30 days, or the account. See [identity](identity.md) |
| `ops.jobs` | operations | The operator. The API asks, follows and reads a state, the worker does the rest. Nobody has a right on the table | With the child, the account or the space. No other end yet |
| `ops.job_events` | operations | The person who asked for the job, through `ops.follow_job` | With the job. A trigger writes it, nobody changes it |
| `ops.receipts` | operations | `api`, `mcp`, for the child of the session only | One day, then erased at the next change of the same child. With the child or the account |
| `iam.owner` | identity | The operator, with a command. One row: the account that reads the alerts. No process has a right on it. See [ADR 0050](../adr/0050-the-owner-is-named-on-the-computer.md) | Goes with the account |
| `ops.alerts` | safeguarding | The operator. `api` adds through a function and reads for the owner through two, `worker` takes through two, and no role has a right on it. Three identifiers, a closed reason or `written`, times. See [ADR 0049](../adr/0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md) | Outlives the family on purpose. No end yet, to decide with T18 |
| `sources.looks` | sources | Everybody, and nobody in it: `api` reads it, `worker` writes it with two functions. A name of the registry, two times and a digest. See [sources](sources.md#the-watch) | The last look only. No end: nothing in it is about a person |
| `ops.model_calls` | operations | The operator. `worker` writes through functions, and no role has a right on it. No person in it. See [budgets](../ai/budgets.md) | 90 days. Outlives the family, without its name |
| `ops.model_steps` | operations | The worker that holds the job, through a function. It can hold an answer that speaks of a child | Until the job ends |
| `iam.users`, `iam.sessions`, `iam.workspaces`, `iam.memberships`, `iam.assistants` | identity | `api`, `mcp` | See [identity](identity.md) |
| `learn.followed_programs` | learners | `api`, for adults only. See [ADR 0032](../adr/0032-a-child-follows-a-grade-from-a-closed-list.md) | With the profile, or when an adult erases it. See [identity](identity.md#profiles) |
| `learn.briefs` | learners | `api`, for adults only. `api` and `mcp` learn where the child of the session starts from `learn.starting_pace` | With the profile, or when an adult erases it. See [identity](identity.md#profiles) |
| `learn.former_briefs` | learners | `api`, for adults only. Only a trigger of `learn.briefs` writes. See [ADR 0053](../adr/0053-what-an-adult-said-can-end-wait-and-go-back.md) | Five for a child and a subject. With the brief, so an erasure takes all |
| `learn.chosen_teachers` | teachers | `api`, `mcp`, for the child of the session only | With the profile |
| `learn.chosen_worlds` | learners | `api`, for the child of the session only. See [ADR 0064](../adr/0064-the-place-of-a-child-is-theirs-alone.md) | With the profile |
| `learn.chosen_views` | learners | `api`, for the child of the session only. See ADR [0066](../adr/0066-a-child-chooses-how-a-lesson-is-seen.md) and [0069](../adr/0069-a-speed-follows-the-child-a-voice-stays-on-the-device.md) | With the profile |
| `learn.microphone_choices` | learners | `api`. Added by an adult, never changed, and read by adults only. The child of the session learns the last one from `learn.microphone_allows`, without who or when. One of `nothing`, `trying` and `answering`. See [ADR 0071](../adr/0071-a-yes-to-the-microphone-is-asked-again-while-it-is-open.md) and [0072](../adr/0072-what-a-child-says-becomes-one-of-four-answers.md) | With the profile |
| `learn.profiles` | learners | `api`, `mcp` | See [identity](identity.md#profiles) |
| `tutor.troubles` | tutoring | `api`, added by the child of the session, never changed. An adult of the family reads it. See [ADR 0067](../adr/0067-a-child-says-that-something-looks-wrong.md) | With the lesson |
| `tutor.sessions` | tutoring | `api`, `mcp`, for the child of the session. An adult of the family reads it, `api` only, see [ADR 0023](../adr/0023-an-adult-reads-facts-and-the-child-knows.md) | With the profile |
| `assessment.attempts` | assessment | `api`, `mcp`, for the child of the session. Added, never changed. The same adults read it | With the profile |
| `content.documents` | ingest | `api`, for the adults of the family only. Added or erased, never changed. See [documents](documents.md) | When an adult erases it, or with the profile |
| `content.readings` | ingest | `api`, for the adults of the family only. It adds an empty one, `worker` writes the text once. See [documents](documents.md#read-the-text) | With the document |
| `content.reading_pictures` | ingest | `api`, for the adults of the family only. `worker` writes them once, before the text. See [documents](documents.md#the-picture-of-a-page) | With the document |
| `content.corrections` | ingest | `api`, for the adults of the family only. One for each line, replaced by the next one. See [documents](documents.md#correct-a-line) | With the document |
| `content.web_choices` | ingest | `api`, for the adults of the family only. Added, never changed: the last one is how the door to the web stands. See [addresses](addresses.md) | With the family |
| `content.web_searches` | ingest | `api`, for the adults of the family only. When a search left, and not which one. See [search](web-search.md#what-is-kept) | A day, then erased at the next search of the family. With the family |
| `content.imports` | ingest | `api`, for the adults of the family only. It adds an address, `worker` writes once which document came. See [addresses](addresses.md) | With its document or the profile. Without a document, when an adult forgets it |
| `content.lesson_drafts` | lessons | `api`, for the adults of the family. It adds an empty one with the choices of the adult, `worker` writes the lesson once, and `api` changes the decision only. `api` and `mcp` show a child the accepted one, for reading. See [lessons that a model writes](../ai/lesson-drafts.md#keep-a-draft) | With the profile |
| `content.page_agreements` | lessons | `api`, for the adults of the family only. It adds a yes and dates its end, and changes nothing else. `worker` receives the text through its job. See [pages in a lesson](../ai/pages-in-a-lesson.md) | With the document or the profile |
| `search.pages` | retrieval | `api`, for the adults of the family only. Two triggers write it, in the transaction that writes a text or a correction. See [documents](documents.md#find-a-page) | With the document |
| `search.passages` | retrieval | `api`, for the adults of the family only. `worker` writes them for one version of a page, a correction erases them. Text can be guessed from them, so they are as private as the text | With the page, at its next correction, or with the document |
| `exports.files` | exports | `api`, for whoever is signed in. An answer key is hidden from a child. Names nobody, see [ADR 0026](../adr/0026-a-file-is-kept-for-its-document.md) | Given for one day, then erased when the next file is kept |
| `assessment.explanations` | assessment | `api`, `mcp`, for the child of the session. Added, never changed. The same adults read it | With the profile |
| `assessment.problem_answers` | assessment | `api`, `mcp`, for the child of the session. Added, never changed. The same adults read it, `api` only. See [ADR 0054](../adr/0054-a-problem-is-a-few-questions-that-code-judges.md) | With the profile |

## Add a migration

1. Add `apps/backend/migrations/versions/r0010_<what>.py` with `revision = "0010"` and `down_revision = "0009"`.
2. Create a schema when the first table needs it. Grant each right to `learniverse_app` by name: nothing is granted by default.
3. Keep the previous release working. Never edit a migration that was shared.
4. The step from each previous revision is tested on an empty schema. When a table holds rows, add a test with rows.
5. Run the integration tests, see [checks](../quality/checks.md#backend).

## Add a table that belongs to a workspace

This one holds the work of a child, which is the usual case. Replace `drafts` and its schema. The integration tests refuse
a new table that forgets the key, the two `ALTER`, the workspace or the profile.

```sql
CREATE TABLE learn.drafts (
    workspace_id uuid NOT NULL,
    id uuid NOT NULL DEFAULT uuidv7(),
    profile_id uuid NOT NULL,
    body text NOT NULL,
    PRIMARY KEY (workspace_id, id),
    FOREIGN KEY (workspace_id, profile_id) REFERENCES learn.profiles ON DELETE CASCADE
);
CREATE INDEX ON learn.drafts (workspace_id, profile_id);
ALTER TABLE learn.drafts ENABLE ROW LEVEL SECURITY;
ALTER TABLE learn.drafts FORCE ROW LEVEL SECURITY;
CREATE POLICY own_profile ON learn.drafts TO learniverse_app
    USING (workspace_id = (SELECT iam.allowed_workspace())
           AND profile_id = (SELECT iam.acting_profile()));
GRANT SELECT, INSERT, UPDATE, DELETE ON learn.drafts TO learniverse_app;
```

- A link to another table of the workspace uses both columns: `FOREIGN KEY (workspace_id, draft_id)`. No test sees a
  link that forgets the first one.
- Keep the `SELECT` around the function: the right is then checked once per query, not once per row.
- Without `WITH CHECK`, the same condition applies to what is written.
- A table that a whole family shares refers to `iam.workspaces` and leaves the profile out. Declare it in
  `SHARED_IN_A_FAMILY`, `tests/integration/row_security.py`, with the reason: every child will read it.
- A table that only adults may read replaces the profile condition with `(SELECT iam.acting_profile()) IS NULL`, like
  `learn.briefs` and `content.documents`.
- A table of the child that adults may also read keeps the rule of the child and gets a second one, `FOR SELECT` only, like
  `tutor.sessions`. It opens the whole family: each query of an adult names the child.
- A table of the adults where a child may read some rows gets a second rule, `FOR SELECT` only, which names the child and the state, like
  `content.lesson_drafts`. Any other row that points to it holds the child in its key.
- In the code, open the transaction with the `Actor` of the session: `kernel/access.py`. For an adult, the workspace can come
  from a request, `actor.at(workspace_id)`, because PostgreSQL checks it. The profile never does.

A person who belongs to no workspace, or names a wrong one, sees zero rows and no error.

## Read the refusals

How many calls were refused, for each hour. The times are in UTC, `user_id` is `iam.users.id`:

```bash
docker compose exec postgres psql --dbname learniverse --command "TABLE ops.refusals ORDER BY hour DESC, times DESC LIMIT 50"
```

`missing_scope` many times: an application insists on what it was not given. `unknown_action`: it uses a name that does not
exist. The meaning of each code is with [its action](../mcp/tools/profile.md).

## Read the jobs

How many jobs are in each state, and since when the oldest one waits. `failure` is a code, never a sentence:

```bash
docker compose exec postgres psql --dbname learniverse --command "SELECT kind, state, failure, count(*), min(due_at) FROM ops.jobs GROUP BY 1, 2, 3 ORDER BY 1, 2"
```

`access_ended`: the person was removed. `unavailable`: something did not answer three times. `worker_lost`: the worker stopped
three times on this job. `broken`: a defect, the log of the worker has the same identifier. `document_gone`: erased before its text
was written. The other codes are with what asked for the job: [a text](documents.md#read-the-text), [an address](addresses.md#for-a-family) or
[a lesson](../ai/lesson-drafts.md#keep-a-draft).

A module that asks for a job calls `ops.ask_job(kind, target)` in the transaction that writes what the job is about. The target
is the identifier of that row.

## Follow a job

`GET /api/v1/jobs/{id}/events`, for the person who asked for it, as a stream of events:

```text
data: {"number": 2, "state": "running", "attempt": 1, "failure": null, "at": "2026-12-31T12:00:00+00:00"}
id: 2
retry: 1000
```

States: `queued`, `running`, `completed`, `failed`. `queued` with a `failure` means that it will be tried again.

| Answer | When |
|---|---|
| 200 | The events after `Last-Event-ID`, then the next ones, for a minute at most |
| 204 | The job has ended and everything was seen. A browser stops coming back |
| 401 `not_signed_in`, 404 `no_such_job` | Also ends a stream that is open. A job of somebody else does not exist |
| 422 `invalid_request` | `Last-Event-ID` is not a number that we give |

A page that uses it opens the stream again after a wait when the browser gives up (`readyState` 2 before the end of the job), and
ignores the numbers that it already showed.

## Repair a role or change a password

Data is kept. Replace the content of the file in `.secrets/`, then:

```bash
docker compose up --detach --wait --force-recreate postgres
docker compose exec postgres psql --quiet --file /docker-entrypoint-initdb.d/roles.sql
docker compose up --detach --wait --force-recreate api worker
```

The first command makes the container read the new file. Between it and the last one, the API can report itself not ready.

### After an update that adds a role

`migrate` stops with "The role … does not exist" and nothing is changed. The last one is `learniverse_worker` (T08-c). Data is kept:

```bash
docker compose -f infra/compose/bootstrap.yaml run --rm bootstrap init
docker compose up --detach --wait --build postgres
docker compose exec postgres psql --quiet --file /docker-entrypoint-initdb.d/roles.sql
docker compose up --detach --wait --build
```

The first command creates the missing password, the third one the role. The first sign-in after this can fail once: the sign-in service
still holds connections to the database that stopped. Try again.

## Not covered yet

- Backup and restore: planned in T23. See risk R13 in [risks](../architecture/risks.md).
