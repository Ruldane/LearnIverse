# Identity data and sign-in

Why it is built this way: [ADR 0007](../adr/0007-sign-in-through-the-api.md). Fictional accounts only until risk R13 of
[risks](../architecture/risks.md) is closed.

## Sign in with a fictional account

Open the start page and choose "Sign in". Two accounts exist, `demo-parent` and `demo-teacher`, with one password made on
this computer. Copy it without showing it:

| System | Command |
|---|---|
| Windows | `Get-Content .secrets/identity_demo_password \| Set-Clipboard` |
| macOS | `pbcopy < .secrets/identity_demo_password` |
| Linux | `xclip -selection clipboard < .secrets/identity_demo_password` |

`DEMO_FIXTURES=false` in `.env` creates no account. It does not delete the ones that exist.

## What is kept

| Field | Purpose | Ends |
|---|---|---|
| `iam.users.issuer`, `subject` | Recognise the same person next time. Opaque identifier | With the account, deletion comes in T18 |
| `iam.users.status` | Refuse a disabled account | With the account |
| `iam.sessions.token_hash` | Recognise the cookie. SHA-256 only | Sign-out, or the first sign-in by anybody after its end |
| `iam.sessions.id_token` | Tell Keycloak which session to end. Holds the identifier, no name | Same |
| `iam.sessions.*_at` | End after 2 hours without use, 12 hours in any case | Same |
| `iam.workspaces.kind`, `created_at` | Know that it is a family space. No name is asked for | Deletion comes in T18 |
| `iam.workspaces.opened_by` | Open one family space per person. The API cannot read it | Emptied when the account is deleted |
| `iam.memberships.*` | Know who enters which space, with which role, since when, until when | With the account or the space |
| `iam.sessions.workspace_id`, `profile_id` | Keep this browser in one child's profile. Empty for an adult | With the session |
| `learn.profiles.alias` | Tell the children apart. A nickname, the page asks not to write the real name | With the space, deletion of one profile comes in T18 |
| `learn.profiles.created_at` | Keep the list in the same order | Same |
| `learn.briefs.subject`, `pace`, `first_help`, `minutes` | Start a lesson at the right place. Today only `pace` in maths is used. Choices from closed lists, no text | When an adult erases it, or with the profile |
| `learn.followed_programs.follows` | Show what a text asks of the grade of a child in maths. The code of a grade, `unknown` or `not_listed`, never the name of a school | When an adult erases it, or with the profile |
| `learn.followed_programs.said_on` | Say when it was true: a grade lasts one school year | Same |
| `learn.followed_programs.version` | Refuse a change made on an old page | Same |
| `learn.briefs.until`, `paused` | Stop using the answers after a day, or for a while | Same |
| `learn.former_briefs.*` | Put back what was replaced: three answers from the same lists, and when. Not who wrote them | Five at most. When an adult erases the answers, or with the profile |
| `learn.briefs.version` | Refuse a change made on an old page. It holds the moment of the last writing: only later lessons can lead to a proposal | Same |
| `learn.chosen_teachers.teacher` | Show the child the teacher that they chose. A name from a closed list | With the profile |
| `learn.chosen_worlds.world` | Open the lesson where the child chose to work. A name from a closed list, that no adult reads | With the profile |
| `learn.chosen_views.*` | Show the lesson as the child chose: one of three sizes of letters, one thing at a time or not, one of three speeds to listen. It can say how a child sees, reads or understands, so no adult and no assistant reads it, and nothing is concluded from it | With the profile |
| `learn.microphone_choices.*` | Open the microphone for one child to try it, or also to say answers, or close it: one of three words, who chose, when. The adults of the family read "you" or "another adult", and never a name | With the profile |
| The sound of the microphone | Show a child that they are heard. It stays in the memory of the page, where code turns it into one of six levels. It is not recorded and not sent | A tenth of a second |
| The sound of an answer that a child says, with the yes of an adult for this | Find which answer it is. At most eight seconds go to the API, then to the container `listener`, which has no way out. Never to the Internet, to a disk or to a log | About a second |
| The words of this answer | The same. They exist in one function of that container, and our API never has them | The same second |
| `learniverse.voice.` and a language, in the storage of the browser and never on the server | Read a lesson with the voice that was chosen on this device. The name of a voice, without the child | When the data of the browser is erased |
| `tutor.sessions.*` | Find a lesson again: which one, its version, start, end. Show the last five to the adults of the family | With the profile |
| `tutor.troubles.*` | Find what looked wrong to the child: the lesson, the number of the question and its two numbers, one of four sentences. The adults of the family read it, and the child is told before the touch. No text of the child, no time | With the lesson |
| `assessment.attempts.*` | Choose the next question: the question, the answer from a closed list, with help or not, what was observed, sent by an assistant or not, time. Show them to the adults of the family, and the child is told. No text of the child | With the profile |
| `assessment.explanations.*` | Answer what the child says about a wrong answer, one of four words, and show it to the adults of the family as their word. The child is told | With the profile |
| `assessment.problem_answers.*` | Find the next question of a problem: its name, the run, the question, a number or a word of the list, with help or not, what was observed, sent by an assistant or not, time. The adults of the family read the last five runs, and the child is told before they answer. No text of the child | With the profile |
| `content.documents.*` | Read later what the adult sent for this child: the file, its type, its size, a digest, the date. Not the name of the file, nor the place or the device of a photo. See [documents](documents.md) | When an adult erases it, or with the profile |
| `content.lesson_drafts.*` | Keep what a model proposed for this child until an adult reads it: the lesson, the language, two choices from closed lists, the model, the rules, two dates, and if an adult accepted it. Not which adult. No word of an adult or of a child, except what a model took from a page | With the profile |
| `content.page_agreements.*` | Send a page to a provider only as an adult agreed: the words, the recipient, who agreed, two dates. Shown to the adults of the family, without who agreed | With the document or the profile. Who agreed, with the account |
| `iam.assistants.*` | Know which child the assistants of an adult act for, and since when | With the choice, the profile or the account |
| `ops.refusals.*` | See an application that insists: hour, channel, action, code, adult, count. No child, nothing of what was sent | At the first refusal after 30 days, or with the account |
| `ops.jobs.*` | Finish long work once: who asked, for which child, kind, an identifier, state, times. No content | With the child, the account or the space |
| `ops.job_events.*` | Say where the work is: a number, a state, an attempt, a code, a time. No content | With the job |
| `ops.receipts.*` | Make a change once: child, adult, action, identifier, a digest of the request, the answer in codes, time | One day, then at the next change of the same child. With the child or the account |
| `iam.owner.user_id` | Who reads the alerts: one account, as an identifier | Until another one is named, or the account is erased |
| `ops.alerts.*` | Tell the owner that a child asks for help: the space, the child and the account as identifiers, one of three reasons or `written` ([ADR 0074](../adr/0074-what-a-child-writes-is-read-for-danger-first.md)), times. The owner reads the nickname of the child next to it, while the profile exists. No name, no word | Outlives the family on purpose, because the danger can be there. No end yet, to decide with T18 |
| Database `identity` | User name and password hash, managed by Keycloak | With the account |

| Exit | What leaves |
|---|---|
| Browser | Two random cookies, out of reach of scripts. The ID token passes once in an address at sign-out |
| API log | The kind of a failure. No access log, because an address can hold a one-time code |
| Keycloak log | No sign-in event: a person can type a password in the field of the name |
| Application connected by an adult | What its actions read: today the nickname of the child who is open, the text of their first problem and what was observed in it, the teacher that they chose, and in their last lesson the question and whether the last answer was right. It may send it to its own provider |
| E-mail to the owner, when a mail account is given | That a child asked for help, when, and a reference. Not who, not why |
| Outside this computer | Nothing else |

Consequence: a failed sign-in leaves no trace. Ten failures in a row still block the account for a while.

Apart from an application that the adult connects and this e-mail, nothing about a space or a profile leaves this computer. No nickname is
written in a log or in the count of refusals. The browser receives the identifier, kind and role of the person's own spaces.

`learniverse_app` can read and add users, not change or delete them. Disabling an account is done by the owner role today.

## Family spaces

| Request | Answer |
|---|---|
| `GET /api/v1/me` | `id` of the person, `acting_as` (`adult` or `learner`), their `workspaces` (`id`, `kind`, `role`), empty for a child, and the `profile` of the child |
| `POST /api/v1/workspaces` | The family space of the person, opened now or before. 409 `family_left` if they were removed from it |

Nobody can be invited or removed from the page yet, see risk R3. The rules of the database are explained in
[database](database.md#add-a-table-that-belongs-to-a-workspace).

## Profiles

Why it is built this way: [ADR 0009](../adr/0009-one-session-one-child.md). `P` is `/api/v1/workspaces/{workspace_id}/profiles`.

| Request | Answer |
|---|---|
| `GET P` | The profiles of the space: `id`, `alias`. Empty for a space of somebody else. 403 `adult_only` for a child |
| `POST P` with `alias` | 201 and the profile. 409 `alias_taken`, 422 `alias_invalid`, 404 `no_such_space`, 403 `adult_only` |
| `GET P/{profile_id}/briefs` | How a lesson starts, one for each subject that has answers. 403 `adult_only`, 404 `no_such_profile` |
| `PUT P/{profile_id}/briefs/{subject}` with `after`, `pace`, `first_help`, `minutes`, and if wanted `until`, `paused` | The answers, their new `version`, `counts` (used today or not) and `before`, the last five that were replaced. `after` is the version that was read, or null. Without `until` and `paused`: no last day, no pause. 409 `brief_changed` |
| `DELETE P/{profile_id}/briefs/{subject}` | 204, even when there was nothing |
| `GET P/{profile_id}/lessons` | The last five lessons of the child, the newest first: `started_at`, `state`, `answers`, and `troubles`: what looked wrong to the child, with `turn`, `first`, `second`, `what`. 403 `adult_only`, 404 `no_such_profile` |
| `GET P/{profile_id}/problems?locale=en` | The last five times of the problem: `started_at`, `state`, and for each answer the story, the question, what was said, with the help or not, and what was observed. Same refusals |
| `GET P/{profile_id}/today` | The `problem`, the start of the next `lesson`, `because`: what decided, `pace`: what counts today of what is written, `waiting`, and `proposal`: null, or another `pace` with its facts and what it would give. Reading it changes nothing. Same refusals. See [ADR 0055](../adr/0055-what-is-used-today-is-read-by-both.md) and [ADR 0056](../adr/0056-a-change-is-proposed-and-an-adult-decides.md) |
| `P/{profile_id}/documents` | See [documents](documents.md) |
| `POST /api/v1/actions/teacher_choose` | For a child, in their own profile. See [the action](../mcp/tools/teacher.md) |
| `POST /api/v1/actions/world_get`, `world_choose` with `world`, `request_id` | For a child: where they work, `mat`, `harbour`, `workshop`, or null before a choice. 409 `no_active_profile`. On the page only |
| `POST /api/v1/actions/trouble_report` with `session_id`, `turn`, `what`, `request_id` | For a child: what looks wrong in their last lesson, `words`, `drawing`, `judged` or `other`. 409 `question_changed`, `no_active_profile`. On the page only |
| `POST /api/v1/actions/view_get`, `view_choose` with `letters`, `one_at_a_time`, `speed`, `request_id` | For a child: how they see a lesson, `usual`, `large` or `largest`, one thing at a time or not, and how fast it is read aloud, `slow`, `usual` or `quick`. Without a speed, it stays as it was. Same refusal. On the page only |
| `GET /api/v1/grades` | The grades that an adult can choose: `id`, `jurisdiction`, `language`, `name`. 401 `not_signed_in`, 403 `adult_only` |
| `GET P/{profile_id}/programs` | What the child follows, one for each subject that has an answer. 403 `adult_only`, 404 `no_such_profile` |
| `PUT P/{profile_id}/programs/mathematics` with `after`, `follows` | The answer, its day and its new `version`. 409 `program_changed`, 422 `no_such_grade` |
| `DELETE P/{profile_id}/programs/mathematics` | 204, even when there was nothing |
| `GET /api/v1/programs/compare_unit_fractions` with `locale` | What official texts ask, by territory, for an adult: see [passages](sources.md#passages). 401 `not_signed_in`, 403 `adult_only` |
| `GET /api/v1/sources` | The official sources, for an adult: see [sources](sources.md). 401 `not_signed_in`, 403 `adult_only` |
| `GET /api/v1/worksheets/unit_fractions` with `locale`, and perhaps `world` | The worksheet of a place, without a solution: `mat` when nothing is said, `harbour`, `workshop`, or `chosen` for the place of the child of the session. An adult who asks `chosen` gets the mat. 401 `not_signed_in` |
| The same address with `/answers` | The answer key. 403 `adult_only` for a child |
| One of these two with `/pdf`, `locale` and `paper`, and `world` for the worksheet | The file, `a4` or `letter`, with the same right. 503 `unavailable` when it cannot be made |
| `POST P/{profile_id}/enter` | For a form: back to the page as this child, or with `profile=unavailable` in the address |

To leave a profile, sign in again: `GET /api/v1/auth/login` always asks for the password. Nobody can rename or delete a
profile from the page yet, T18.

## Assistants

An adult opens one child to the applications that they connect. Steps for a person: [connect](../mcp/connect.md).

| Request | Answer |
|---|---|
| `GET /api/v1/assistant` | `profile_id` of the child who is open, or null. 403 `adult_only` for a child |
| `PUT P/{profile_id}/assistant` | 204. Another child ends the access given before. 404 `no_such_profile` |
| `DELETE /api/v1/assistant` | 204. Ends every access |

## Change a secret

Replace the content of the file in `.secrets/`, then:

| File | Then |
|---|---|
| `identity_client_secret` | `docker compose up --detach --wait --force-recreate identity api` |
| `identity_demo_password` | `docker compose up --detach --wait --force-recreate identity` |
| `identity_admin_password` | Used at the very first start only. Change the password in Keycloak first, then the file, or `identity` stays unhealthy |

`session_key` was made in T01-a and nothing reads it: sessions need no key.

## Open the administration

It is closed from outside on purpose. Use `kcadm.sh` inside the container `identity`, as `infra/identity/apply.sh` does.
