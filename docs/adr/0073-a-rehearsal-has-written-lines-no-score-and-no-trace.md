# 0073: A rehearsal has written lines, no score and no trace

- Date: 2027-01-02
- State: Accepted
- Ticket: [T16-f](../tickets/T16/T16-f.md)

## Context

The blueprint asks for a third place, where a child rehearses a conversation with the microphone. To ask for a book, or to say that one did not understand, can be harder
than a fraction. But a child who makes up their own words can also write that somebody hurts them, and nothing here could read it yet ([risk R1](../architecture/risks.md)).
And a mark on how somebody speaks would be a mark on an accent.

## Options

1. Free words, and a model of a provider that answers. Refused before the owner has chosen what may leave ([risk R15](../architecture/risks.md)). It belongs to the tutor,
   T17.
2. Free words, and a puppet that answers the same thing whatever is said. It would look like listening, and it is not.
3. Written lines to choose from, each with its answer, and a voice that may say them.

## Decision

- **Option 3.** Three conversations of three passages, in `modules/labs/content/`. Each passage has three lines, and each line has its answer and a note. The next passage
  follows from every answer.
- **No line is the right one, and there is no score.** The note says what a line does in a conversation, such as "a short question". It never says how the child is, nor how
  they speak.
- **No trace.** A rehearsal lives in the memory of the page. There is no table, no record for an adult, and no migration. The page sends nothing when a line is chosen.
- **The whole text goes to the page**, with the lines that were not chosen. In the lesson, a solution is hidden. Here, there is none.
- **A puppet plays the other person**, drawn as a sock with two buttons, so that nobody takes it for somebody.
- **The voice is the way of [ADR 0072](0072-what-a-child-says-becomes-one-of-four-answers.md)**: hold or touch twice, read "I heard: …", say yes. The container gives back
  `first`, `second`, `third` or `nothing`.
- **The server says which lines are listened for.** The page sends a language, a conversation and a passage, never a sentence: it cannot make the container look for a word
  of its choice.
- **A line is heard by the share of its words, in order**: at least half of it, and clearly more than of the two others (0.3). A child forgets "please", and it is still
  their line.
- **The same yes, with other words for the adult.** `answering` now speaks of the studio too: the same sound, the same container, the same use, ten seconds in the place of
  six. No real family has given this yes yet. After a real one has, a change like this needs another question.
- **On paper, two role cards**, with a place for "my own words". There, a person listens.

## What was measured

288 new sounds, by four synthetic adult voices that were not all used to choose the two numbers, higher or not, in silence or in a noise of voices, sent to the real
service:

| Said | English | French |
|---|---|---|
| A whole line: found | 79 of 81 | 81 of 81 |
| About six words in ten of a line: found | 25 of 27 | 26 of 27 |
| Something else: taken for a line | 1 of 36 | 1 of 36 |

No line was taken for another one. An answer took 0.07 s, and 0.15 s at most. "I have a cat at home" was taken for a line: this is why the child confirms. While the numbers
were chosen, on 342 other sounds, one French voice was hard to understand for the model, and only 18 of its 38 lines were found. Another list, word by word, made no such
mistake but found fewer lines in English (78 of 81 against 81). **No child was recorded, and no person has spoken to it yet.**

## Consequences

- Nothing says whether rehearsing helps a child. An adult who wants to know asks the child.
- Another conversation is a text in two files. Each word has to be known by the model: a browser test asks the real service for every passage.
- No teacher has read the lines. They are ours, and the card of an adult on the start page says so.
- The browser opens the microphone for `/learn` and `/studio` only.

## Rollback

Go back to the previous commit, then `docker compose up --detach --remove-orphans`. No data exists.

## Revisit when

T17 brings a tutor that can read free words, with the owner's choice about R1 and R15. Or a teacher reads the lines.
