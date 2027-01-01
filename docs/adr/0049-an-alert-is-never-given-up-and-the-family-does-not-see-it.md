# 0049: An alert is never given up, and the family does not see it

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-f2](../tickets/T12/T12-f2.md)

## Context

The owner decided on 2027-01-01 that an e-mail goes to them by itself when something is wrong with a child (risk R1). Today a child can write nothing
in the application: every answer is a closed choice. The danger can come from an adult of the family, who holds the account and can erase the child.

## Options

| | A job in the queue that exists | A table of its own that is also the list of what must leave |
|---|---|---|
| When the mail server is down | Three tries in about half a minute, then given up | Tries until it worked |
| Who can see it | The job belongs to the account of the adult, and goes with it | Nobody of the family, and it stays |
| Code | One more kind of job | Three small functions and a loop |

| | The worker sends the e-mail | A process of its own sends it |
|---|---|---|
| What a fault can take out | Every document that the worker can open, with a way out and a mail password | A time and a reference |
| Effort | Less code | A small process and two networks, only when a mail account exists |

## Decision

- **The child touches one of three sentences.** No word of theirs is taken, by the page or by the database.
- **The help numbers are written in the page.** They ask nobody, so they are there when nothing answers, and before anything is sent.
- **An alert has no link to the family, the child or the adult that could erase it.** The application can only add one. No page and no action reads it.
- **It is tried again after 1, 4 and 16 minutes, then every hour, without an end.** Each failure is an error in the log of the worker.
- **The same sentence of the same child within ten minutes is one alert.** Another sentence is another alert.
- **Two e-mails are better than none.** After a stop at the wrong moment, the same letter leaves twice, with the same identifier.
- **The letter holds a time and a reference.** Not who, not why: it travels through other companies.
- **The mail account, and a way out, belong to one process** that has no database. They come with a second file, as for a provider
  ([ADR 0041](0041-the-key-comes-with-a-second-file.md)). Without it, the alerts wait.
- **No assistant can raise one.** An application of somebody else must not speak for a child here.
- **The child is told that the message may not be read at once**, and never that somebody is coming.

## Consequences

A child can raise an alert by mistake or as a game. The owner answers it all the same.
An alert outlives an erased family, with three identifiers and no name. How long it stays is to be decided with the erasing of accounts (T18).
An alert says nothing about what a child would write to a tutor: there is no such place yet. The ticket that opens one must use this same door.
Migration: 0030 adds a table and three functions. The previous release does not know them.
Failure path: the server is down. The child reads that it did not go through, and the numbers stay on the page.
