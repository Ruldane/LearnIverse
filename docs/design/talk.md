# Talk to someone

Route `/talk`, for a child, and readable by anybody. Code: `apps/web/src/features/talk/`, `apps/web/src/design/talk/`.
Why: [ADR 0049](../adr/0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md). The letter to the owner: [runbook](../runbooks/alert-mail.md).

**No person who works in child protection has read these words.** That is needed before the first real child (R1).

## Two structures

| One question at a time, then the right number | Everything on one page, the numbers first |
|---|---|
| Less to read | Nothing to answer before help is in sight |
| A wrong answer hides the right number, and each step can fail | Longer on a telephone |

The second one was kept. In the first ten seconds, a child sees a number that they can touch.

## Order on the page

1. It is not your fault, and people can help you.
2. The numbers of one country, the one for a danger right now first. The other countries are one touch below.
3. An adult you trust, and another one if this one does not listen.
4. For a child who is signed in: three sentences. One touch tells the owner. No text, no second question.

## States

| State | What the child sees |
|---|---|
| Server down, signed out, unknown | 1 to 3. They are in the page itself |
| Ready | The three sentences |
| Leaving | "One moment…". A second touch does nothing |
| Kept | "It is written down", with the focus, and not to wait for an answer. The buttons are gone |
| Not kept | It did not go through, try again, and do not wait for it. The buttons stay |
| An adult | 1 to 3, and one sentence that says what a child finds here |

After a reload the page asks again. It never shows that somebody asked for help before: another person can hold the same screen.
The browser still keeps the address `/talk` in its history, and the page does not pretend otherwise.

The link has the same words everywhere: on the start page and in the lesson. They were chosen to be different from "Help me first", which is about a problem of maths.

## The numbers

Read on 2027-01-01. Read them again at each release. A number that was not read on one of these pages is not shown.

| Country | Numbers | Read on |
|---|---|---|
| France | 119, and it does not show on the bill | `allo119.gouv.fr` |
| France | 3114 | `3114.fr` |
| France, European Union | 112, and 114 by text message | `service-public.gouv.fr`, card F33954 |
| United Kingdom | 999 | `gov.uk`, 999 and 112 |
| United Kingdom | 0800 1111, Childline | `gov.uk`, report child abuse, and `nhs.uk`. The page of Childline refuses programs and was not read |
| Canada | 1-800-668-6868, and 686868 with CONNECT or PARLER | `kidshelpphone.ca`, `jeunessejecoute.ca` |
| Canada | 988, and 911 | `988.ca` |
| United States | 1-800-422-4453, and 911 | `childhelphotline.org` |
| United States | 988 | `988lifeline.org` |

The country comes from the languages of the browser. A page in French believes a French-speaking country only: many browsers in France say American English.
