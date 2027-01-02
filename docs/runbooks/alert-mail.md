# Receive an e-mail when a child asks for help

For the owner of the application, on the computer where it runs. Why it is built this way: [ADR 0049](../adr/0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md).
Until this is done, every alert is kept and waits, and the log of the worker says so.

## Set the mail account

You need a mail account that lets a program send: most services call it an "app password". Use an account made for this, not your main one.

1. Create `.secrets/mail_account.json` with your own values. Git ignores this folder. Nobody else should type or read it.

   ```json
   {
     "password": "the app password",
     "host": "smtp.example.org",
     "port": 465,
     "user": "learniverse@example.org",
     "to": "you@example.org"
   }
   ```

   `port` is 465 or 587, the two that are encrypted. `user` is also the sender.

2. Send yourself a trial:

   ```powershell
   docker compose -f compose.yaml -f infra/compose/mail.yaml run --rm --build mailer python -m learniverse.entrypoints.mailer trial
   ```

   Expected: `Sent.`, then a letter that says that it is a trial. Look among the unwanted ones too.

3. Start the application with it:

   ```powershell
   docker compose -f compose.yaml -f infra/compose/mail.yaml up -d --build
   ```

   To never forget the second file, write in `.env`: `COMPOSE_PATH_SEPARATOR=,` and `COMPOSE_FILE=compose.yaml,infra/compose/mail.yaml`.
   The browser tests then send you real letters. Give them `COMPOSE_FILE=compose.yaml`.

## Say who the owner is

One account reads the alerts on `/alerts`. Nobody can become it from a browser.

1. Sign in with the account, and open `/alerts`. Choose "That is me": the page shows a command.
2. Run it in the folder of the application. Expected: `Done. This account reads the alerts, and no other one.`
3. Open the page again. The start page now says how many alerts wait.

To change the owner, do the same with the other account. It replaces the first one.

## Who is it?

`/alerts` shows the nickname of the child, the sentence that they touched, or that they wrote something that looks like a danger, and the account of the adult as an identifier. This command finds the name
of this adult in the sign-in service, and changes nothing. Put the identifier of the page in place of `ACCOUNT`:

```powershell
docker compose exec postgres psql -U postgres -d identity -c "SELECT username, email FROM user_entity WHERE id = 'ACCOUNT'"
```

The address in the letter is the one of `PUBLIC_URL`. With `127.0.0.1`, it opens on the computer of the application only.

**Do not tell the family before you are sure that the danger is not there.** In France, 119 also advises an adult who worries about a child, day and night.

## When no letter comes

| The log of `worker` or `mailer` says | Then |
|---|---|
| `no mail account` | The application was started without the second file |
| `mail_account.json: look again at …` | The named lines of the file are wrong |
| `SMTPAuthenticationError` | The password or the user is refused. Many services want an app password |
| `SMTPRecipientsRefused`, `SMTPSenderRefused` | The address is refused by the mail server |
| `SSLCertVerificationError` | The mail server could not prove who it is. Check `host` |
| `gaierror`, `TimeoutError`, `ConnectError` | No way to the mail server. The next try comes by itself |
| `Pool overlaps with other one` | Give other ranges: `MAIL_SUBNET` and `MAIL_OUT_SUBNET` in `.env` |

An alert that waits leaves by itself within the hour after the repair.
