# The studio

`/studio`, from the start page of a child. Code: `apps/web/src/features/studio/`, `apps/web/src/design/studio/`. The conversations:
`apps/backend/src/learniverse/modules/labs/content/`. Decision: [ADR 0073](../adr/0073-a-rehearsal-has-written-lines-no-score-and-no-trace.md). Third direction of the
blueprint, after [the harbour](harbour.md) and [the workshop](workshop.md).

## Idea

A puppet theatre. A sock with two buttons for eyes says something, and the child has three strips of the script to answer. Under the stage, the conversation is written as
music is: passage by passage. In the first ten seconds: choose a poster, read what the puppet says, say a line.

## What differs

| | [The mat](lesson.md) | [The harbour](harbour.md) | [The workshop](workshop.md) | The studio |
|---|---|---|---|---|
| Space | One column | The land, and the sea until the edge | A bench with a sentence | A stage from edge to edge, and a score under it |
| Main gesture | Mark, then confirm | Put on the boat | Build a sentence | Say a line, aloud or by touch |
| Where one goes next | The next question | The next question | The next question | On, back to this passage, or to any passage at the end |
| Progress | The number of the answer | Parcels | Sentences that hold | What was said, in the score |
| End | A sentence | The boat leaves | The proofs | The curtain falls, and the whole text stays |

In gray and mirrored, the stage and the score are still there: checked on pictures.

## Structures compared

| Structure | Verdict |
|---|---|
| A column of messages, as in a telephone | Rejected: it looks like writing to somebody, and what is difficult goes up and away |
| A stage for now, and a score for the whole | Chosen: one thing happens at a time, and a passage can be found and played again |

## States

| State | What the child sees |
|---|---|
| Not known yet | "Checking…" |
| The server does not answer | "The conversations cannot be read now." Never that there is none |
| At the door | Three posters, each with its goal. "No line is wrong, nobody marks you, and nothing is kept." |
| Their turn | What the puppet says, three lines. In the score: "It is your turn…", and "Still to come" |
| A line was said | The answer of the puppet, the line, a note, "Go on" or "Say it another way" |
| At the end | The curtain is down. Each passage has "Play passage 2 again" |
| The microphone | Only with the yes of an adult. The states of [the lesson](lesson.md#say-the-answer), with "I did not recognise one of the three lines. That happens, and it is not a mistake." |
| "One thing at a time" | The score waits for the end |
| On paper | Two role cards to cut, with the same letters, and lines for "my own words". No stage, no button |

## Rules to keep

- No word such as right, wrong, good or better about a line. A note says what the line does.
- What comes next is not told: "Still to come" has no text.
- After each gesture, the keyboard goes to what is said on the stage. Tab then finds the first thing to do.
- "Listen" reads the stage and the lines, not the score again. It is silent while the microphone is open.
- A line that is touched always wins over a sound that is still being understood.
- Nothing moves alone.
- Leave, "Talk to someone" and how the page is seen stay at the top. Nothing is kept, so a problem on the page is shown to an adult, and not sent.

## Not checked

A child, a teacher, a real phone, a real screen reader, a real printer, zoom at 200 percent, and what a child feels when they say a line to a sock.
