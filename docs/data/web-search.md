# Search for a page on the web

An adult chooses a question made of our words, and reads which pages an engine names. The engine is invented today: nothing leaves.
Decision: [ADR 0062](../adr/0062-a-search-is-chosen-by-its-name.md). The page: [search for a page](../design/pages-from-school.md#search-for-a-page).
Before it: [the door](addresses.md#for-a-family).

## Routes

For an adult: 401 `not_signed_in`, 403 `adult_only`.

| Request | Answer |
|---|---|
| `GET /api/v1/web/questions` | `engine`, and the `questions`: `id`, `skill`, `kind`, `language`, `grade`, `jurisdiction`, `words`. Without a class, `grade` and `jurisdiction` are `null` |
| `POST /api/v1/workspaces/{workspace_id}/web/searches` with `{"question": "compare_unit_fractions.exercises.fr-ce1"}` | `engine`, the `words` that left, and at most 10 `candidates`: `address`, `title`, `extract` |

| Refused | Why |
|---|---|
| 404 `no_such_question` | It is not one of ours. Nothing left |
| 404 `no_such_space` | Not an adult of this family |
| 409 `search_closed` | The door is not at `searched` |
| 409 `too_many_today` | 20 in 24 hours for a family |
| 503 `unavailable` | The engine failed, or said nothing for 10 seconds. It counts in the 20 |

No candidate means that the engine found nothing. A failure never looks like it.

## Add words

In `apps/backend/src/learniverse/modules/ingest/content/words.json`: each skill and each kind in every language, on one line. A new kind is also added to `Sort`, in
`domain/searches.py`, and to the words of the page. These words leave: no name of a person, a school or a publisher.

## What is kept

`content.web_searches`: the family and the time. A line is erased by the first search that follows, once it is a day old, or with the family.

## Connect a real engine

Not done, and not before the owner said yes to a price. `Engine`, in `modules/ingest/ports.py`, is what it has to do. It needs a process of its own with a
key and a way out, a budget for the installation, and its terms read for what may be shown.
