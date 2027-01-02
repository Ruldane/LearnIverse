# 0069: A speed follows the child, and a voice stays on the device

- Date: 2027-01-02
- State: Accepted
- Ticket: [T16-b](../tickets/T16/T16-b.md)

## Context

One voice at one speed does not suit everybody. A child who understands slowly needs more time, and a voice that one child likes tires another.
The voices are not the same on two devices, and the name of a voice is a text that the browser writes.

## Options

1. Keep both on the server. A text from the browser enters the database, tells which system the family has, and is of no use on the next device.
2. Keep both on the device. Nothing new on the server, and a child who changes device starts again with a speed that is too fast.
3. The speed on the server, the voice on the device.

## Decision

- **Option 3.** The speed is one of three words, `slow`, `usual`, `quick`, in the row of the letters, `learn.chosen_views`.
  [ADR 0066](0066-a-child-chooses-how-a-lesson-is-seen.md) asked for one table when a third choice comes: this is it. Only the child reads it, for the same reason.
- **The voice is in the storage of the browser**, one for each language. It is the first thing that Learniverse keeps there. It holds the name of a voice, and neither a child nor a sign-in.
- **A voice that was kept is not trusted.** It is looked for among the voices that are local today. Gone, or remote now, it is not used, and the first voice of the device reads.
- **One gesture hears and chooses.** The name of a voice says nothing to a child. Each button says one sentence, and the last one that was touched reads the lesson.
- **Six voices at most**, the preferred one of the browser first. A phone can have forty.
- **The speeds are measured, not guessed.** With 1.25, a usual value, Chrome on Windows reads exactly as before. With 1.5 it is 10 percent faster, and Edge 20. With 0.6, 24 and 39 percent slower.

## Consequences

- Two children on the same device share the voice, and not the speed. Each one can change it with two touches.
- The same word is not the same speed in two browsers. A page cannot know it.
- The word "speed" is used because "pace" is already what an adult says about the start of a lesson.
- A page that was open before the update sends no speed: the one that was chosen stays.

## Rollback

Go back to the previous commit. Migration 0042 adds a column with a usual value, that the previous release neither reads nor writes. The name of a voice stays in the browser, unused.

## Revisit when

T16-c gives one voice to every device: the choice of a voice can then follow the child. Or when a child has listened, and the three speeds are not the right ones.
