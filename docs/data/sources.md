# Official sources

Programs and guides of school authorities, that somebody opened and read. Why it is a file:
[ADR 0030](../adr/0030-the-registry-of-sources-is-a-file-of-the-repository.md). What each one says of fractions, and what refused:
[fractions](../../references/curricula/fractions.md). A page that a family sends is never one of them: see [documents](documents.md).

The registry is `apps/backend/src/learniverse/modules/sources/content/registry.json`. The module `sources` checks it when the API starts.

## Route

`GET /api/v1/sources`, for an adult. 401 `not_signed_in`, 403 `adult_only` for a child. Each source has the fields of the file, and three more:

- `allowed`: the uses that a page really allows. Empty for the five sources of today.
- `since_read`: what [a later look](#the-watch) found, with `found` and `on`. Empty when nobody looked since it was read. That never means
  "unchanged".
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
3. Write in `sha256` the digest that the robot gives, for a file or for a web page, on the day when you open it: [how](#look-by-hand). Without it, nobody can watch the source.
4. Say each right on its own: `fetch`, `store`, `index`, `send_cloud`, `quote`, `adapt`, `redistribute`. `allowed` needs `stated_at`, the page that
   says it, and its `read_on`. The name of a license is not enough.
5. Leave `review` empty. Only a named and qualified person fills it: `by`, `on`, `until`.
6. A new edition is a new entry. Write its `id` in `replaced_by` of the old one, and keep the old one.
7. Say on the card of `references/curricula/` what the data cannot say. Run `backend-checks`.

## The watch

The worker looks at each source that was read, when the [door of the installation](addresses.md#for-the-installation-open-the-door-and-close-it) is open. Why, and how politely:
[ADR 0061](../adr/0061-a-robot-looks-at-the-official-sources-and-keeps-a-digest.md).

| `found` | When |
|---|---|
| `same` | The digest is the one of the registry |
| `changed` | It is another one |
| `gone` | The site says 404 or 410 |

Left alone: a source without `sha256`, one whose right `fetch` is `refused`, and one that is replaced. When a site does not answer, the last answer
stays. The log of the worker says why:
`source ID was not looked at: fetcher: CODE`, with the codes of [addresses](addresses.md#what-is-asked-of-the-service-and-what-comes-back).

`sources.looks` has one row for each source: `source_id`, `next_at`, `looked_at`, `sha256`. No text, and nobody's name. A row stays when its source
leaves the registry, and nothing reads it.

When a source changed: open it, compare it with the passages, then write the new `sha256` and `read_on`, or a new entry for a new edition. The
sentence on the page goes away by itself.

### Look by hand

With the door open. Expected: `seen:` and the digest, or the reason.

```powershell
docker compose exec fetcher python -m fetcher.trial https://example.com/ /look
```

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
| `to_look_at_again` | The review of the passage has ended, or the source, or a text it depends on, is out of date, not in force yet, to review again, changed or gone |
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
