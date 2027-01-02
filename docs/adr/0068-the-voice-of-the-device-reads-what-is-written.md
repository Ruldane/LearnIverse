# 0068: The voice of the device reads what is written, and no other voice does

- Date: 2027-01-02
- State: Accepted
- Ticket: [T16-a](../tickets/T16/T16-a.md)

## Context

A child who reads with effort does a lesson on reading before the lesson on fractions. Every browser can speak, and most of the voices that it offers are not on the computer.
Measured on a family computer with Windows 11 in French: Chrome offers 22 voices, 3 of them local. Edge offers more than 300, the same 3 local. The local ones are French, and none is English.
A remote voice sends the text to the company of the browser, and nothing on the page shows it.

## Options

1. Let the browser choose. It works in nearly every language, and the words of a child's lesson leave the computer without a question to anybody.
2. A voice of our own, in a container. The same everywhere. It needs a model on each computer, and its size, its memory and its license are not measured yet.
3. The voices of the device that say they are local, and nothing when there is none.

## Decision

- **Option 3 now, and option 2 in T16-c** for the devices that have no voice for the language.
- **A voice is used only when the browser marks it as local** (`localService`), and it is always given by name. Without a name, the browser takes the voice that it prefers.
- **The page itself is read**, passage by passage, in its order. There is no second text to keep in step: what is heard is what is written, in every place. What is put away is not read.
- **The passage that is heard is marked**, by a background and by a line under it. The page does not scroll by itself: a piece would move under a finger that is about to touch it.
- **Any change of what is read is silence**: an answer, a step, a language. So is leaving the page. Taking a piece is not one.
- **Fractions are said as fractions**, by the language of the passage. "1/3" alone is heard as a date, or as "one slash three".
- **A voice that says nothing is not a voice that spoke.** One browser was seen that lists three voices and ends each sentence at once, without a sound. A passage that ends without having begun, a fault,
  or five seconds without a start: the page says that the voice does not work, and sends the child to an adult.
- **Nothing is read without a touch**, and nobody is told that a child listened.

## Consequences

- On a device without a local voice for the language of the page, the child sees no button (until [ADR 0070](0070-a-voice-of-our-own-chosen-by-measure.md)). An adult can [add a voice](../runbooks/voices.md).
- An accepted lesson can be in another language than the page. Its words need a voice of that language, and the page says when a part was not read.
- The names of most buttons are not read. A child who cannot read at all still needs somebody.
- We trust the browser when it says "local". Nothing on our side can verify it.

## Rollback

Go back to the previous commit. Nothing is kept, and no service was added.

## Revisit when

T16-c gives a voice of our own, or a browser is found that calls a remote voice local.
