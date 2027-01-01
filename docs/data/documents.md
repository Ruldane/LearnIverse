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

```json
{
  "id": "…", "asked_at": "…", "state": "completed", "failure": null,
  "pages": [[{"text": "Exercise 4.", "left": 0.1, "top": 0.2, "width": 0.4, "height": 0.03, "how": "recognised", "score": 91}]]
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

When readings wait for long: `docker compose logs worker extractor`. Each line says a type, a size, a duration and a code, never a word of
the page.

## See how much is kept

```bash
docker compose exec postgres psql --dbname learniverse --command "SELECT kind, count(*), pg_size_pretty(sum(size)) FROM content.documents GROUP BY kind"
```
