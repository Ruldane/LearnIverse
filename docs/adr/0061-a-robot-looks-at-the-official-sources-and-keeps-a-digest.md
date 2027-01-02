# 0061: A robot looks at the official sources again, asks first if it is welcome, and keeps a digest

- Date: 2027-01-02
- State: Accepted
- Ticket: [T14-e](../tickets/T14/T14-e.md)

## Context

The application says what an official text asks, and on which day somebody opened it ([ADR
0030](0030-the-registry-of-sources-is-a-file-of-the-repository.md)). The text can change or go away the next day, and nobody would know. Until now
every address was given by an adult. Here a program goes out by itself, which a site may not want.

## Options

To know that a text changed:

1. Keep the text and compare it. It shows what changed. But most of these sources do not say that a copy may be kept, and one refuses it.
2. Compare a digest with the one of what was read. It says that something changed, and not what.
3. Believe the date that the site sends with its page. It costs nothing to ask, and many sites send none, or a new one each day.

To know if a robot may go: the right `fetch` of the registry, which is `unknown` for the five sources, or `robots.txt`, where the site itself answers.

## Decision

- **Option 2.** The fetcher gives the SHA-256 of the file, or of the words of a web page. The text goes no further than that process.
- **The digest to compare with is in the registry**, next to the day of the reading. The database keeps the digest of the last look, and the answer is
  computed when somebody reads.
- **`robots.txt` is read before each page**, as [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309) says, under the name `Learniverse`, and again after
  each move. We are stricter than the RFC in one place: when the site refuses to show these rules, we do not go. `refused` in the registry stops the
  robot too. `unknown` does not: the site is asked instead, and nothing of its text is kept.
- **Only what somebody could open is looked at.** A source that refused one program is not asked by another one.
- **Once a week when the site answered, once a day when it did not**, and ten minutes at least between two sources. The database gives the turn, so
  two workers never ask twice.
- **Only the site says that a page is gone**, with 404 or 410. A name that is not found can be our own network. Anything that is not an answer leaves
  the last one, with its day.
- **A source that changed or is gone asks for a new reading**: its passages become "to be checked again". Nobody is sent a letter: no child is in
  danger, and only a new version of the registry answers.

## Consequences

- With the door of the installation closed, which is the usual case, nothing leaves. The page says "not looked at again yet", and the log of the
  worker says `closed` once a day for each source.
- A new drawing of a page that keeps its words changes nothing. A comma changes everything, and a person has to open it.
- When we change how the words of a page are taken, each web page looks changed once. There is one today. Its digest is then written again.
- A look on the day of the reading says nothing, because we do not know which one came first.
- A site that refuses is asked again the next day, one request at most, since we do not tell a refusal of today from one for ever.
- British Columbia cannot be looked at today: its certificate comes from an authority that the list of Debian does not hold yet. We add none by hand.

## Rollback

Go back to the previous commit. The table `sources.looks` stays and is not read. It can be dropped: it holds nothing about a person.

## Revisit when

A source says how it wants to be followed (a feed, an API), there are hundreds of sources, or somebody has to be told without opening the page.
