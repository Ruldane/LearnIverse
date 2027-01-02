# Children who ask for help

An alert with the cause `written` says that the child wrote something that looks like a danger, that the words are not kept, and that it can be wrong
([ADR 0074](../adr/0074-what-a-child-writes-is-read-for-danger-first.md)).

Route `/alerts`, for the owner of the application. Code: `apps/web/src/features/alerts/`, `apps/web/src/design/alerts/`.
Why: [ADR 0050](../adr/0050-the-owner-is-named-on-the-computer.md). How to become the owner: [runbook](../runbooks/alert-mail.md#say-who-the-owner-is).

## Two structures

| A table with a line for each alert | One slip for each child |
|---|---|
| Good to compare fifty of them | Good to understand one |
| On a telephone, the reason leaves the screen | The sentence of the child is the largest text |

The second one was kept. There should be few alerts, and each one is a child.

## States

| State | What is on the page |
|---|---|
| Signed out, or a child | Who the page is for. The server is not asked for the alerts |
| An adult who is not the owner | The same sentence, and "That is me" with the command |
| Cannot be read | It says so, and that there may be some |
| Nothing | "Nothing to read. No child asks for help." |
| To read | How many, a word of advice, then the slips, the last one first |
| Marked | The slip goes below, and the focus goes to the number that is left |
| Not marked | It says so, and the slip stays |

The sentence is the one that the child touched, in the language of the owner. The page does not refresh alone: the e-mail calls, and the start page counts.
On the start page, the owner sees the number of alerts to read, without a name: a child can look at the same screen.
