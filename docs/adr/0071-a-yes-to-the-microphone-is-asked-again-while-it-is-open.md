# 0071: A yes to the microphone is for what the adult read, and is asked again while it is open

- Date: 2027-01-02
- State: Accepted
- Ticket: [T16-d](../tickets/T16/T16-d.md)

## Context

A child will answer with their voice (T16-e). Before that, an adult has to decide, and to be able to take the decision back at any moment. The browser asks too, but it asks whoever is in front of it:
the child. And it keeps the answer for the site, not for a child.

## Options

For the choice:

1. One setting for the family. Simple, but a sister of six gets what was decided for a brother of fourteen.
2. One choice for each child, yes or no.
3. One choice for each child, that names what is allowed.

For taking it back in the middle:

1. The server pushes the news to the page on an open connection. Fast, but a connection that is silently cut looks like "nothing new".
2. The page asks again, each second, only while the microphone is open.

## Decision

- **A choice for each child, that names what is allowed**: `nothing` or `trying` today. An adult who read "the sound stays in the page" did not agree to a sound that leaves it. T16-e will add
  another word, with another question, like the door to the web ([ADR 0058](0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md)).
- **The choices are a list** in `learn.microphone_choices`. The application can add one, and cannot change or erase any. Who chose nothing has `nothing`.
- **The child's page learns the last choice only**, through a function of the database. Not who decided, nor when: it could start a quarrel at home.
- **The page asks again each second while the microphone is open**, and closes it when the answer is not a certain yes. Two seconds without an answer are not a yes.
- **It also closes** after thirty seconds, when the page is hidden, and when it is left.
- **In this lot, a microphone that can be tried**: a permission that opens nothing could not be tested. The sound is turned into six levels in the page. Nothing records it, and no request holds it.
- **The browser is told too**: `Permissions-Policy` refuses the microphone on every page but the lesson, and the camera and the place of the device everywhere.
- **No assistant can open it.** There is no action for it in the catalog.

## Consequences

- From the gesture of the adult to silence: about a second, three at most when the server does not answer.
- One small request each second, for thirty seconds at most.
- The yes of the browser stays when the adult takes theirs back. Only the settings of the browser can change it. Our page no longer asks for the microphone, and this is what protects.
- A person who changes the code of the page in their own browser can open their own microphone. Nothing of it reaches us. T16-e has to check the choice on the server, before and after the work.
- The microphone needs an address in HTTPS, or this computer itself. On a tablet that opens Learniverse through the home network in HTTP, the browser refuses it and the page says so.

## Rollback

Go back to the previous commit. Migration 0043 adds a table and a function that the previous release never reads.

## Revisit when

T16-e sends a sound to a container. A family asks for a yes that ends by itself. Or a school decides for a class.
