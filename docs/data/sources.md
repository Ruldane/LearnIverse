# Official sources

Programs and guides of school authorities, that somebody opened and read. Why it is a file:
[ADR 0030](../adr/0030-the-registry-of-sources-is-a-file-of-the-repository.md). What each one says of fractions, and what refused:
[fractions](../../references/curricula/fractions.md). A page that a family sends is never one of them: see [documents](documents.md).

The registry is `apps/backend/src/learniverse/modules/sources/content/registry.json`. The module `sources` checks it when the API starts.

## Route

`GET /api/v1/sources`, for an adult. 401 `not_signed_in`, 403 `adult_only` for a child. Each source has the fields of the file, and two more:

- `allowed`: the uses that a page really allows. Empty for the five sources of today.
- `state`, for today in UTC. The first line that fits is the answer:

| `state` | When |
|---|---|
| `not_read` | Nobody could open it. Nothing else is known |
| `out_of_date` | `applies_until` has passed, or another edition replaces it |
| `not_in_force_yet` | `applies_from` is still to come |
| `unreviewed` | It was read, and no qualified person has checked what we say of it |
| `to_review_again` | The review has ended |
| `reviewed` | A named person checked it, and the review still holds |

## Add or change a source

1. Open the page today. A page that refuses stays in the registry with `read_on` empty, and nothing is written from memory.
2. `published_on`, `applies_from`, `applies_until` and `read_on` are four different days. Leave empty what the source does not say.
3. For a file, write its SHA-256 in `sha256`.
4. Say each right on its own: `fetch`, `store`, `index`, `send_cloud`, `quote`, `adapt`, `redistribute`. `allowed` needs `stated_at`, the page that
   says it, and its `read_on`. The name of a license is not enough.
5. Leave `review` empty. Only a named and qualified person fills it: `by`, `on`, `until`.
6. A new edition is a new entry. Write its `id` in `replaced_by` of the old one, and keep the old one.
7. Say on the card of `references/curricula/` what the data cannot say. Run `backend-checks`.

## Passages

What a source says of a skill of ours. Why it is never a table of grades:
[ADR 0031](../adr/0031-a-passage-is-tied-to-a-skill-never-a-grade-to-a-grade.md). The page: [what schools ask for](../design/programs.md).

The file is `apps/backend/src/learniverse/modules/curriculum/content/passages.json`. It is checked with the registry when the API starts.

`GET /api/v1/programs/compare_unit_fractions` with `locale`, for an adult. 401 `not_signed_in`, 403 `adult_only`. One entry for each territory
of the registry: `jurisdiction`, `passages`, and `not_read`, the sources that nobody could open. Both lists may be empty.

| `relation` | The source asks for |
|---|---|
| `exact` | This skill |
| `broader` | This skill and more |
| `narrower` | A part of it |
| `related` | Something close, not this |

| `label`, for today in UTC | When |
|---|---|
| `to_look_at_again` | The review of the passage has ended, or the source, or a text it depends on, is out of date, not in force yet or to review again |
| `verified` | The passage was reviewed, and the source and each text it depends on are `reviewed` |
| `found` | Every other case |

To add one: open the source today, copy the name of the grade and of the section as they are written there, say in our words what it asks, in
every language, and leave `review` empty. The source must be in the registry with its `read_on`.

## Grades

`content/grades.json`, next to the passages, holds what an adult can choose for a child ([ADR 0032](../adr/0032-a-child-follows-a-grade-from-a-closed-list.md)).
To add one, open the text, copy the name of the grade as it is written there, and name its source. An `id` is a territory and a grade. It is
written in the answers of families: never change it, and never give it to another grade.

The names of today were read on 2027-01-01: the four headings of the French guide, the contents of the page for England, and the title of each
page of British Columbia from K to 9.
