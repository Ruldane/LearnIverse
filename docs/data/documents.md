# Documents

Photos and PDFs that an adult sends for one child. Why it is built this way: [ADR 0027](../adr/0027-documents-in-the-database.md).
The page that sends them, and what the browser changes before: [pages from school](../design/pages-from-school.md).
Fictional documents only until risk R13 of [risks](../architecture/risks.md) is closed.

`D` is `/api/v1/workspaces/{workspace_id}/profiles/{profile_id}/documents`.

| Request | Answer |
|---|---|
| `GET D` | The documents of the child, the newest first: `id`, `kind`, `size` in bytes, `width` and `height` of a picture once it is upright, `added_at` |
| `POST D` | 201 and the document. The body is the file, `Content-Type` its type. The same file again gives the same document |
| `GET D/{id}/content` | The file, to download. 404 `no_such_document` |
| `DELETE D/{id}` | 204, even when there was nothing |

All of them: 401 `not_signed_in`, 403 `adult_only` for a child, 404 `no_such_profile`.

## What is refused

| Answer | When |
|---|---|
| 415 `unknown_type` | The type is not `image/jpeg`, `image/png` or `application/pdf` |
| 415 `not_that_type` | The first bytes are those of something else |
| 413 `too_large` | More than 15 MB for a picture, 50 MB for a PDF. Said before the end of the transfer |
| 413 `too_many_points` | More than 64 million points once opened |
| 422 `unreadable` | Cut, or badly built |
| 409 `no_room` | The family would pass 300 MB or 200 documents |
| 408 `too_slow` | Nothing for 15 seconds, or more than 5 minutes in all. The place is free at once. The proxy gives this answer after a minute only |
| 503 `unavailable` | This person is sending another file, or three people are. Try again |

The limits are in `modules/ingest/domain/documents.py` and `transports/http/reception.py`. The table repeats the largest size and the
first bytes.

## What a photo loses

| Kept | Not kept |
|---|---|
| The picture, its colours, its way up | Place, date, device, author, comments, the small copy, the film of a moving photo |

A PDF keeps everything that is inside it, also the name of its author. Only the extractor opens it.

## Read the text

An adult asks for each document. The `worker` takes the job, the `extractor` opens the file in a process that has no secret, no database
and no way out, and the worker writes the text. Why: [ADR 0028](../adr/0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md).

| Request | Answer |
|---|---|
| `POST D/{id}/reading` | 202 and the reading. Asked twice, the same one. After a failure, a new one. 404 `no_such_document` |
| `GET D/{id}/reading` | The last reading. 404 `no_reading` when nobody asked, or when the document is not there |
| `GET D/{id}/reading/{reading}/pages/{page}/picture` | The page of a PDF as a JPEG, in the same place as its lines. 404 `no_picture`. See [below](#the-picture-of-a-page) |
| `PUT D/{id}/reading/{reading}/lines/{page}/{line}` | The correction that is kept. 409 `line_changed`, 404 `no_such_line`. See [below](#correct-a-line) |

```json
{
  "id": "…", "asked_at": "…", "state": "completed", "failure": null,
  "pages": [[{"text": "Exercise 4.", "left": 0.1, "top": 0.2, "width": 0.4, "height": 0.03, "how": "recognised", "score": 91}]],
  "corrections": [{"page": 0, "line": 0, "text": "Exercise 5.", "version": "…"}]
}
```

`state` is `queued`, `running`, `completed` or `failed`. `pages` holds the lines of each page, in order, and is `null` before the end.
A page can have no line. A place goes from 0 to 1 on the page as it is shown. `how` is `written` when the PDF holds the text, then
`score` is `null`. `score` is the lowest that Tesseract gives to a word: **it is not a chance of being right**.

| `failure` | Meaning | Ask again? |
|---|---|---|
| `locked` | The PDF has a password | Send it without one |
| `too_many_pages` | More than 150 | Cut it |
| `too_slow` | A page took two minutes of work, or the document 15 minutes | Cut it |
| `unreadable` | Nothing can open it, or the answer was not lines on a page | Send a photo |
| `unavailable` | The extractor did not answer three times | Yes |
| `worker_lost`, `broken`, `access_ended`, `document_gone` | See [the jobs](database.md#read-the-jobs) | Yes, when the document is still there |

What is read badly: a fraction with one number above the other, handwriting, spaces inside a sum (`12 + 7 =` gives `12+7=`), a table,
and **the way up of a page with very few words**: turn it on the mat before keeping it. Nothing read here is used in a lesson before an
adult has seen it.

### The picture of a page

A browser does not open a PDF here. The extractor draws each page when it reads it, and the picture is kept beside the text. Why:
[ADR 0029](../adr/0029-a-picture-of-each-page-is-kept-with-its-text.md).

- `page` counts from 0. 2000 points at most on the longest side, in colour. The worker checks it like a photo that somebody sends.
- `no_picture` for a photo (the document is the picture), for a page that could not be drawn, for the pages that come after 50 MB of
  pictures, and for a PDF that was read before migration 0021. The text is there all the same.
- The pictures do not count in the 300 MB of a family. They go with the document.

### Correct a line

```json
{ "after": null, "text": "Exercise 5." }
```

`page` and `line` count from 0. `after` is the `version` of the correction that the person had in front of them, `null` when there was none.
`text` is `null` when the line is left out.

- What the program read never changes. A correction is kept beside it, and the last one wins only when it names the one before.
- 409 `line_changed`: somebody else was there first. Read again, show both texts, and let the person choose.
- The same words sent again give the same correction, also after an answer that was lost.
- A line is 1 to 5,000 characters. Line breaks become spaces, and invisible characters are taken away.
- To put a line back, send what was read. Only the last correction is kept, without who wrote it.
- An adult can correct after another one without a warning when they saw the other text. That is the intent.

When readings wait for long: `docker compose logs worker extractor`. Each line says a type, a size, a duration and a code, never a word of
the page.

## See how much is kept

```bash
docker compose exec postgres psql --dbname learniverse --command "SELECT kind, count(*), pg_size_pretty(sum(size)) FROM content.documents GROUP BY kind"
```

The pictures of the pages of a PDF:

```bash
docker compose exec postgres psql --dbname learniverse --command "SELECT count(*), pg_size_pretty(sum(octet_length(content))) FROM content.reading_pictures"
```
