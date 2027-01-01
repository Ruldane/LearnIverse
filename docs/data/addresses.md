# Open an address

The service `fetcher` opens one public address and gives back what is there. Since T14-a. Nobody asks it yet: an adult will in T14-b.
Decision: [ADR 0057](../adr/0057-an-address-is-opened-by-a-process-with-nothing-to-lose.md).

## Open the door, and close it

It is closed in the usual installation: nothing leaves, whatever the address. To open it, for this process only:

```powershell
docker compose -f compose.yaml -f infra/compose/research.yaml up -d --build --wait fetcher
```

Try it. Expected: `opened: https://example.com/, text/html,` and a size.

```powershell
docker compose exec fetcher python -m fetcher.trial https://example.com/
```

Close it. The trial then says `not opened: closed`.

```powershell
docker compose up -d --wait fetcher
```

The closed service keeps no way out: its network has none. To remove the other one, which stays empty: `docker network rm learniverse_web_out`.

## What is asked and what comes back

`POST /open`, with the address as the body. One at a time.

| Status | What comes back |
|---|---|
| 200 | One line of JSON, then the file as it was sent. The line has `address`, after every move, `kind` and `charset`, which is `null` when the site said nothing |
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
| `unreachable` | Anything else: no answer, cut in the middle, an error of the site | Later |

What comes back is what a stranger wrote. Who asks checks it like a file that somebody sent, and never follows what it says.

## What leaves, and what is kept

| To whom | What |
|---|---|
| The service that looks up names | The name of the site |
| The site | The path that was given, the name `Learniverse`, the types that we read, and the Internet address of this house |
| The log | A size, a duration and a code. Never the address |
| Our disk | Nothing. The folder is in memory and erased after each address |

The path can itself say something about a person. T14-b shows the whole address to the adult before it leaves.
