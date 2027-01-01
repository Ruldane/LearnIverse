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

## Who is it?

The letter has a time and a reference. This command reads the last alerts, and changes nothing:

```powershell
docker compose exec postgres psql -U postgres -d learniverse -c "SELECT a.id, a.raised_at, a.reason, p.alias, a.workspace_id, a.sent_at FROM ops.alerts a LEFT JOIN learn.profiles p ON p.id = a.profile_id ORDER BY a.raised_at DESC LIMIT 20"
```

| `reason` | The sentence that the child touched |
|---|---|
| `hurt` | Someone hurts me or scares me |
| `very_bad` | I feel very bad, or I want to hurt myself |
| `something_else` | Something else worries me |

An empty `alias` means that the profile was erased after the alert. A page for this comes with T12-f3.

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
