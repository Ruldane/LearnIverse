# 0070: Where the device has no voice, one of ours reads, chosen by measure

- Date: 2027-01-02
- State: Accepted
- Ticket: [T16-c](../tickets/T16/T16-c.md)

## Context

[ADR 0068](0068-the-voice-of-the-device-reads-what-is-written.md) reads a lesson with the voices that stay on the device. A family computer with Windows 11 in French has three, and none in English: a
child who opens the lesson in English saw no button. The other voices of the browser send the words to a company.

## What was measured

Four small models that speak English and French on a processor, each in a container without network. 16 sentences of the lesson in each language, 134 words in English and 141 in French. "Words missed" is the
number of words that another program, Whisper small, wrote differently after it listened. It counts its own faults too ("conte" for "compte"): it compares voices, and does not judge them.
"Time" is the time to make one second of sound, with four processors allowed and the best setting found.

| Voice | License of the voice | Files | Words missed, English | French | Time | Memory |
|---|---|---|---|---|---|---|
| **Piper 1.9.3, `cori` and `siwis`, medium** | CC BY 4.0 | 2 x 63 MB | **1** | **9** | **0.05 to 0.12 s** | 0.23 GB for each language |
| Piper, `upmc` | CC BY-SA 4.0 | 77 MB | | 21 | the same | the same |
| Supertonic 3, voice F1, 5 steps | OpenRAIL | 398 MB | 2 | 9 | 0.17 s | 0.5 GB |
| Pocket TTS, voices `alba` and `fantine` | CC BY 4.0 | 2 x 225 MB | 2 | 13 | 0.43 s, two processors | 1.2 GB, and 1.1 GB of libraries |
| Kokoro 82M, `af_heart` and `ff_siwis` | Apache 2.0 | 92 MB, and 27 MB of voices | 1 | 14 | 0.31 to 0.35 s | 0.5 GB |

Then the chosen voices read 48 real texts of the pages in each language, through the real service: 16 words missed of 575 in English, 42 of 607 in French. Short words that are tied together
are the weak point ("leçon", "l'a lue"). "AI" is heard as "eye": no text that is read aloud has it.

## Options

1. Piper. The fastest, the lightest and the best understood in French. Its program is under GPL 3, like `espeak-ng` that it contains.
2. Supertonic 3. One file for 31 languages and no GPL. Its license asks to pass its rules of use on to every person who uses it, to follow its new versions, and keeps a right to restrict.
3. Kokoro. The freest license for the model, three to seven times slower, and `espeak-ng` is there too.
4. A voice on the Internet. Better, paid, and the words of a child's lesson leave the computer.

## Decision

- **Option 1, as a program that is run and never imported.** `apps/speaker` starts Piper by its own command line, one for each language, and gives it one line at a time. Our code holds no code of Piper,
  and this repository distributes neither the program nor an image: each computer builds its own. This is how Poppler is used too ([ADR 0028](0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md)).
- **No way out, no secret, no database**, and a network where only the API is. The files have their version and digest in `infra/models.lock.json`.
- **The API is asked with the words of one passage and its language**, by anybody who is signed in, in the body of a request. Neither the words nor the sound are kept, and no log holds a word.
- **A route, and not an action of the catalog**, like the search in the pages of a child and the sheets to print: it changes nothing and decides nothing. An assistant has no use for a sound.
- **The device first.** Its voice starts sooner, the child may have chosen it, and nothing is sent. Ours reads when there is none for the language, or when the one of the device says nothing.
  A voice that the child is trying is never replaced: they would believe that they heard it.
- **Each passage is made while the one before is heard**, so nobody waits between two.
- **The speed is changed by the browser**, which keeps the pitch: 0.75 and 1.25, the average of what the voices of Windows do. One sound serves the three speeds.
- **The browser may play a sound that our page received** (`media-src blob:`), and no sound of another site.
- **A program that has grown is replaced, and the two languages take turns.** The program gives no memory back: a sentence of 600 letters without a full stop costs 0.5 GB. The first version passed
  1 GB when both languages had such sentences, and 6 requests of 48 failed. Above 0.4 GB, the next sentence has a new program. Together, they were not faster.
- **What the program would take for an order is read as words**: a line end, a sign of control, two brackets.

## Consequences

- Every device now has "Listen", in English and in French, as long as the container runs. Down or busy, the page says so and the child can try again.
- 0.3 to 0.6 GB of memory more for lessons, 0.9 GB at most in our trials, with a limit of 1.5 GB. And 130 MB taken from huggingface.co at the first build.
- One voice for each language. It is not offered next to the voices of the device.
- On two slow processors, the longest text that is allowed, 600 letters, takes about nine seconds. Those of a lesson have 400 at most.
- The two voices are recordings of real people, published for this use. Their names are in [voices](../runbooks/voices.md#the-voices-of-learniverse), as the license asks.
- No person has listened yet. Whether the license of a program that is only run touches the license that the owner will choose (risk R12) is a question for a qualified person.

## Rollback

Go back to the previous commit, then `docker compose up --detach --remove-orphans`. Nothing is kept anywhere.

## Revisit when

A person finds a voice unpleasant or hard to follow. Or a third language is added. Or the images are distributed, which is the moment when the GPL asks for more.
