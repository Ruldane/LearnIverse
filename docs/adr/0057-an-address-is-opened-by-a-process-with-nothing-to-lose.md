# 0057: An address is opened by a process with nothing to lose, and the door is closed twice

- Date: 2027-01-02
- State: Accepted
- Ticket: T14-a

## Context

T14 lets the application read the web: an address that an adult gives, then the official sources. Who writes an address, or a site that sends somewhere
else, can try to make our own computer ask for something inside: another service, the router of the house, the address where a cloud keeps its
passwords. And until an adult opens it, nothing may leave at all (blueprint s02, s10).

Inputs: a few addresses a day, one at a time is enough (assumed). The worker has no way out today, and has the password of its database role.

## Options

1. The worker opens addresses itself. No new service, but the process that writes in the database gets a way out to the Internet.
2. A filtering proxy made by others, in front of the worker. Tried code, but one more program to follow, and the worker still reads what a stranger sends.
3. A small service, `fetcher`, without secret or database, like the extractor ([ADR 0028](0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md)).
4. A paid service that reads pages. It has a price, and it learns every address that a family gives.

## Decision

- Option 3, with the library of Python only. It receives one address and gives back one file, or a code.
- The door is closed twice in the usual installation: the service says `closed` before it reads the address, and its network has no way out. A second file,
  `infra/compose/research.yaml`, opens both, for this process only. It is the same pattern as the key of a provider ([ADR 0041](0041-the-key-comes-with-a-second-file.md)).
- An address is `http` or `https`, on its usual port, with a name in letters. A number in place of a name is refused, in every form.
- A name is looked up once. Every address that it gives must be public, or nothing is connected. The connection then goes to the address that was
  checked, and not to the name again: a name that changes its answer between the two changes nothing. Each move to another page starts again from there.
- Five moves at most. A secure address never becomes one that is not, and a wrong certificate is refused.
- Web pages, PDF, JPEG and PNG. 3 MB for a page, and the limits of a file that an adult sends for the others. Nothing compressed is asked or taken.
- Each address has its own process, with limits, a folder in memory that is erased, and 60 seconds in all. One at a time.
- The site receives the name `Learniverse` and nothing else: no cookie, no page before, no language, no word about who asks.
- The log has a size, a duration and a code. Never the address.

## Consequences

- When the door is open, this process can also reach the network of the house: only its own code stops it. Nothing in Docker Compose filters by address. Who takes over
  the process, and not only what it is asked, would pass. It has no secret and no data to take with it.
- Sites that refuse programs stay closed. Tried on 2027-01-02: `www.education.gouv.fr` and `eduscol.education.fr` refuse. We do not pretend to be a browser.
  An adult can still save the page as a PDF and send it.
- A site reached by a number, or on another port, cannot be opened. Nobody needed one.
- Differs from the plan: no proxy, and a name is accepted as Python writes it in IDNA 2003, so a few names with `ß` lead elsewhere than in a browser.

## Rollback

Go back to the previous commit, then `docker compose up -d --remove-orphans`. Nobody asks this service yet, and it keeps nothing.

## Revisit when

An adult waits because another address is open, a needed source lives on another port, or the application runs on a server next to other machines: then a firewall
is needed around `web_out`.
