# T16: the lesson can be heard, then answered aloud

Result to prove for the lot: a child listens to a lesson and answers it with their voice, an adult can take the microphone back in the middle, and everything can still be done with the written words.
No voice and no text goes to a service outside of the computer.

| Ticket | One observable result |
|---|---|
| [T16-a](T16-a.md) | In every place, a child touches "Listen" and hears what is written, with a voice of their device. What is read is marked, and nothing goes out |
| [T16-b](T16-b.md) | A child chooses a voice and a speed after hearing them, and finds the speed again |
| [T16-c](T16-c.md) | On a device without a voice for its language, the lesson is heard all the same: a container of ours speaks |
| [T16-d](T16-d.md) | An adult allows the microphone for one child. It is off at first, and taking it back stops it at once, even in the middle of a lesson |
| [T16-e](T16-e.md) | A child holds a button and says their answer. They see what was understood and confirm it themselves. The sound is thrown away |
| [T16-f](T16-f.md) | The studio, third direction of the blueprint: a child rehearses a conversation, with the microphone or without it |

Source: blueprint [s15](../../../references/blueprint/v1/s15.md) and [s16](../../../references/blueprint/v1/s16.md).

The order has a reason. To listen asks for no permission and no new service, so it comes first. The permission of the microphone comes before the microphone. T16-c and T16-e each need a model on
the computer: its size, its memory and its license are measured before it is chosen, as in [ADR 0034](../../adr/0034-a-local-model-chosen-by-measure.md).

Measured on 2027-01-02, on a family computer with Windows 11 in French: Chrome and Edge both offer three French voices that stay on the device, and **no English one**. All the others, 19 in Chrome
and more than 300 in Edge, say that they are remote. This is why T16-c exists.

T16-d opens the microphone for a trial only: a bar that moves. A permission that opens nothing could not be tried, and an adult who read that the sound stays in the page did not agree to more. T16-e
asks them another question, and the page says what happens to the sound before the button.

The cutting can change when a ticket teaches something: this page then says why.
