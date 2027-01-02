# Open an address

An adult gives the address of a web page, a PDF or a picture, and it becomes a document of one child. Two doors must be open: the one of the family, and the one
of the installation. Both are closed at first. Decisions: [ADR 0057](../adr/0057-an-address-is-opened-by-a-process-with-nothing-to-lose.md) for the service that opens
an address, [ADR 0059](../adr/0059-only-the-words-of-a-web-page-are-kept.md) for web pages, [ADR 0058](../adr/0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md) for the family. The page: [from the web](../design/pages-from-school.md#from-the-web).

## For a family

`W` is `/api/v1/workspaces/{workspace_id}`, `D` is `W/profiles/{profile_id}/documents`.

| Request | Answer |
|---|---|
| `GET W/web` | `opens`, which is `closed`, `given` or `searched`, and the last 20 `changes`, the newest first: `opens`, `by_me`, `at` |
| `PUT W/web` with `{"opens": "given"}` | The same. The same choice again is not a change. `searched` also lets [searches](web-search.md) leave |
| `POST D/imports` with `{"address": "https://…"}` | 202 and the import. The same one while it waits. A new one after a failure, or once it is done |
| `GET D/imports` | The addresses given for this child, the newest first |
| `DELETE D/imports/{id}` | 204. Nothing happens once it has a document: it goes with it |

All of them: 401 `not_signed_in`, 403 `adult_only`. 404 `no_such_space` or `no_such_profile`.
To give an address: 409 `web_closed` when the door of the family is closed, 409 `too_many_today` after 50 in a day, 422 `invalid_request` for what is not an address.
What follows `#` is never sent, so it is not kept. An address with a password is refused, so it is not kept either.

```json
{
  "id": "…", "address": "https://school.example/paper.pdf", "asked_at": "…", "state": "completed", "failure": null,
  "document_id": "…", "opened_address": "https://school.example/new/paper.pdf", "opened_at": "…"
}
```

`state` is `queued`, `running`, `completed` or `failed`. `failure` is one of the [codes below](#what-is-asked-of-the-service-and-what-comes-back), or:

| `failure` | Meaning |
|---|---|
| `web_closed` | The door of the family was closed meanwhile. Before the address left, or the file was thrown away |
| `web_not_set_up` | The door of the installation is closed |
| `web_page` | Only on addresses given before 2027-01-02, when web pages were refused. It can be given again |
| `not_that_type`, `unreadable`, `too_many_points`, `no_room` | As for [a file that is sent](documents.md#what-is-refused) |
| `unavailable` | The service did not answer three times |
| `worker_lost`, `broken`, `access_ended`, `import_gone` | See [the jobs](database.md#read-the-jobs) |

### The same address again

Once it is done, the same address is another question. The same file gives the same document, with two imports: `opened_at` of the newest is the day of the last look.
Another file gives another document, and the first one stays. What ties them is the `address`, and the newest import with a document is the version of today.
Why: [ADR 0060](../adr/0060-another-version-lies-beside-the-one-that-is-kept.md).

## For the installation: open the door, and close it

It is closed in the usual installation: nothing leaves, whatever the address. To open it, for this process only:

```powershell
docker compose -f compose.yaml -f infra/compose/research.yaml up -d --build --wait fetcher
```

Try it. Expected: `opened: https://example.com/, text/plain,` and a size.

```powershell
docker compose exec fetcher python -m fetcher.trial https://example.com/
```

Close it. The trial then says `not opened: closed`.

```powershell
docker compose up -d --wait fetcher
```

The closed service keeps no way out: its network has none. To remove the other one, which stays empty: `docker network rm learniverse_web_out`.

## What is asked of the service, and what comes back

`POST /open`, for an address that a person gave, with the address as the body. One at a time.

| Status | What comes back |
|---|---|
| 200 | One line of JSON, with `address`, after every move, and `kind`. Then the file as it was sent, or [the words](#the-words-of-a-web-page) of a web page as `text/plain` |
| 403 | `closed`: nothing was read, looked up or asked |
| 422 | One of the codes below |
| 503 | `busy`: another address is open |

| Code | What happened | Trying again can help |
|---|---|---|
| `not_an_address` | Not `http` or `https`, another port, a password in it, a number in place of a name, or more than 2,000 letters | No |
| `not_public` | The name leads to this computer, to the network of the house, or to an address kept for something else. Nothing was connected | No |
| `not_found` | No such name, or the site says 404 or 410 | No |
| `not_secure` | A wrong certificate, or a secure page that leads to one that is not | No |
| `refused_by_site` | The site wants an account, a payment, or does not want programs | No. Save the page as a PDF and send it |
| `too_many_moves` | More than five | No |
| `unknown_type` | Neither a web page, nor a PDF, a JPEG or a PNG. Or compressed, which we did not ask for | No |
| `too_large` | More than 3 MB for a page, 15 MB for a picture, 50 MB for a PDF | No |
| `too_slow` | More than 60 seconds, or a silence of 10 | Later |
| `no_text` | A web page without words. Often a program builds them in the browser | No. Print the page to a PDF and send it |
| `unreachable` | Anything else: no answer, cut in the middle, an error of the site | Later |

| `not_for_robots` | For `/look` only: the rules of the site keep robots away from this page | No. A person can go |

`POST /look` is the same visit by a robot that no person sent. It reads `robots.txt` first and obeys it, then gives `{"sha256": "..."}`, the digest of
the file or of the words, and never the text. There, a name that nobody knows is `unreachable`: only the site says `not_found`. Who asks: [the
watch](sources.md#the-watch).

What comes back is what a stranger wrote. Who asks checks it like a file that somebody sent, and never follows what it says.

## The words of a web page

The title, then one heading, paragraph, line of a list or row of a table on each line. The HTML itself is erased with the folder of the service.

| Taken | Left out |
|---|---|
| The part that the page calls main, or its article. Without one, the whole page | Menus, headers, feet, forms, buttons, programs, comments, boxes beside the article |
| Links inside a sentence, as words | Lists of links with their heading, the addresses of links |
| Cells of a row, with a bar between them | Pictures, except a formula that is a picture and is described |
| Fractions as `3/4`, `1 1/2`, powers as `x²` or `2^(x)` | What the page hides, signs that nobody sees, marks of footnotes |

- A formula that is not understood gives the words of its author, or `[…]`. Two numbers that only a style puts apart are `1 […] 2`, because they can be a fraction.
- The letters are those that the file shows, then those that the site says, then the page. Nothing said: UTF-8, then Windows.
- What can be wrong: a menu that does not say what it is, an article in a strange place, a formula written for a program (`\frac`). Read the lines before using them.

## What leaves, and what is kept

| To whom | What |
|---|---|
| The service that looks up names | The name of the site |
| The site | The path that was given, the name `Learniverse`, the types that we read, and the Internet address of this house |
| The log | A size, a duration and a code. Never the address |
| The disk of the service | Nothing. The folder is in memory and erased after each address |
| Our database | The file, or the words of a web page, the address that was given, the one that answered and when. For the adults of the family only, and erased with the document |

The address itself can say something about a person. The adult types it, and nothing adds a word to it.
