# 0072: What a child says becomes one of four answers, and the words stay in a container

- Date: 2027-01-02
- State: Accepted
- Ticket: [T16-e](../tickets/T16/T16-e.md)

## Context

A child who finds it hard to read or to aim at a button can say "one third". Something has to turn the sound into an answer. But a microphone hears everything: the name of a brother, a quarrel, what
hurts. Once these words are written somewhere, they can be kept, read, or sent to somebody.

## What was measured

Answers that were invented and said by about 220 synthetic voices: as an adult, a little higher, and much higher, in silence and with a noise of voices. One answer in four is something else: another
fraction, "can I have a snack", silence. Each model in a container without network, two processors. "Found" is the answer that was said, "another" is an answer that the child did not give.

| Model | License | Files | Found, English | French | Time for an answer | Memory |
|---|---|---|---|---|---|---|
| **Vosk small, with a closed list of sentences** | Apache 2.0 | 41 and 42 MB | **95 %** | **99 %** | **0.1 s** | 0.3 GB |
| Canary 180M flash | CC BY 4.0 | 207 MB | 86 % | 83 % | 0.6 s | 0.7 GB |
| Parakeet TDT 0.6B v3 | CC BY 4.0 | 653 MB | 83 % | 82 % | 0.6 s | 0.9 GB |
| Whisper base, by faster-whisper | MIT | 145 MB | 85 % | 62 % | 2.1 s | 0.3 GB |
| Whisper small, the same | MIT | 484 MB | 87 % | 77 % | 3.5 s | 0.6 GB |

The last four heard the same 330 sounds, and the first one all 880 of them. These models write any word, so a short answer is easily another one: "one ninth" becomes "one night". The list of
the first one was written while looking at these sounds. On 360 new ones, its real service found **93 % in English and 97 % in French**. It gave another answer 4 times in 272, and took something
else for an answer 4 times in 88: "un douzième" sounds like "un deuxième". The list needs a word for "something else": without it, 25 of 218 other sentences became an answer in the place of 7, and
"Somebody hit me at school" was "the first one". **No child was recorded, and no person has spoken to it yet.**

## Options

1. A model that writes everything, then a search in the text. Our program would hold the words of a child.
2. A model that can only hear a list of sentences, and a service that gives back which answer it was.
3. The recognition of the browser. In Chrome it sends the sound to a company.
4. A paid service on the Internet. Refused before the owner has chosen ([risk R15](../architecture/risks.md)).

## Decision

- **Option 2, in `apps/listener`.** It receives a sound of eight seconds at most, a language and the two pieces of the question. It gives back `first`, `second`, `unsure` or `nothing`. The words
  exist in one function of that container, and no log holds them, nor which answer it was. Our API never has them.
- **The container has no way out, no secret and no database.** It shares the network of the speaker, because Docker has few ranges left ([risk R10](../architecture/risks.md)).
- **The child confirms.** What was understood is a sentence on the page, with "Yes, this is my answer" and "No". Until then the lesson knows nothing. Two things that disagree, such as "one third of
  the second strip", are `nothing`: the page does not choose for the child.
- **Another word and another question for the adult**: `answering`. Who agreed to a sound that stays in the page did not agree to one that leaves it ([ADR 0071](0071-a-yes-to-the-microphone-is-asked-again-while-it-is-open.md)).
- **The server reads the choice before it receives the first byte, and again when the answer is there.** Taken back meanwhile, the answer is thrown away. The page still asks each second.
- **The page makes a plain sound before it sends it**, so that no program of the server opens a file made elsewhere. When the page heard only silence, it sends nothing.
- **Hold, or touch twice.** Not every hand can hold. The same button does both, by touch and by key. It ends alone after six seconds.
- **One microphone at a time, and the lesson is not read aloud meanwhile**: the page would answer its own voice.
- **The answer that is confirmed is an answer like any other.** Nothing says that it was spoken. Hesitating, an accent or a mistake of the model never counts against a child.
- **No assistant can use it.** It is a route, not an action of the catalog.

## Consequences

- **Nobody reads what a child says, so nobody can be warned by it.** "Somebody hit me" gives `nothing`. The page says that the computer only understands answers, and that somebody can be
  talked to. "Talk to someone" stays on each screen ([risk R1](../architecture/risks.md)).
- A word that is not in the list is never understood. Another subject needs another list.
- 0.3 GB of memory more, and 83 MB taken from huggingface.co at the first build.
- The microphone needs HTTPS, or this computer itself, as in ADR 0071.

## Rollback

Go back to the previous commit, then `docker compose up --detach --remove-orphans`. Migration 0044 only accepts one more word. The previous release does not know it, and keeps the microphone closed.

## Revisit when

A person tries it with their own voice, above all a child with the agreement of their adults. Or a lesson asks for something else than one of two pieces. Or a child rehearses a conversation (T16-f).
