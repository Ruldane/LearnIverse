# Lesson page

Route `/learn`. Code: `apps/web/src/features/lesson/`, `apps/web/src/design/bench/`. What the server says:
[lesson actions](../mcp/tools/lesson.md).

The same lesson can be done [at the harbour](harbour.md) and [in the workshop](workshop.md). This page is about the mat, and about what is true in every place.

## Idea

The start page is a sheet on a cutting mat. Here the sheet is put away: two strips of paper lie on the mat, and the child
compares them. After a difficulty, they are cut. In the first ten seconds the child reads one question, touches a strip, and
confirms.

## Structures compared

| Structure | Verdict |
|---|---|
| One more question at the bottom of the start sheet | Rejected: far down a long page, next to text for adults |
| The mat, with one question at a time, on its own address | Chosen: one gesture, and the strips use the whole width |

## Gesture

Touching a piece chooses it, a button confirms. With two pieces, a touch by accident would be a mistake that the child did not
make. The three choices are ordinary radio buttons: arrows, space and enter work, and a screen reader says them.

## Teacher

The drawing that the child chose stays at the end of the title, with "You chose Pico.", from the first question to the end. Its
tip is written between the slip and the strips, because it speaks about the strips. A bubble that opens was rejected: one more
gesture, and something that covers the pieces. Before a choice, the place stays empty and nothing is asked.

## States

| State | What the child sees |
|---|---|
| Before the first lesson | What it is, and "Start" |
| First question of a lesson that an adult [accepted](lessons.md) | Before it: what the lesson is for, the explanations, and an example that is solved. Then "Go to the question" |
| Question | The words, two whole strips or two whole pizzas, "I don't know", "This is my answer", and "Help me first" with what it changes |
| Help asked before an answer | "Here are the strips", the same question and the same number. What was chosen is cleared |
| Nothing chosen | "Choose one first." |
| Wrong answer | "Not this one. How did you choose?", four answers of the child, and "Go on without saying". No strip yet |
| After it | One sentence that answers what the child said, or "Not this one.", the same question, the strips cut and one part coloured |
| "I don't know" | "That's fine.", then the same help |
| Between two questions | The two pieces of the question that was just answered, for as long as the child wants |
| First question | Two strips, or two pizzas with closer numbers. The server chooses, see [ADR 0052](../adr/0052-the-start-of-a-lesson-is-chosen-once.md). The page never says why |
| End, found without help | "Finished. You found the last ones without help.", and from which day to do it again. "Earlier is fine too." |
| End, too hard | "That's enough for this time.", and the next day, or with somebody. Nothing says failed |
| Without a clear answer | One sentence with a red line, and where the lesson is now |
| Nobody, or an adult, or the server stopped | "Your lesson cannot be shown." and the way back |

## The words of an accepted lesson

They come before the first question, and "Read the explanation again" is under each question. Written above every question, they would push the
strips down the page. Reading them again is free: nothing is sent, and it is not counted as help. The example is cut, because it is solved and no
question uses its two numbers together. The words say their own language to a screen reader. The page says that an adult accepted them.

When an AI wrote them, one more sentence says it, and that it can be wrong. It is under the words, in the same slip, and short: the bottom of each page already
says to show an adult what looks false. The server tells it with `by_ai`, never the name of a model. For the invented provider, nothing is said: no AI wrote.

## How to see

At the top of every place, three letters A that grow, then "One thing at a time". Decision: [ADR 0066](../adr/0066-a-child-chooses-how-a-lesson-is-seen.md).

| Structure | Verdict |
|---|---|
| The same page with less colour and fewer words | Rejected: the child still does everything at once |
| Steps: read, then act, each with its number and one button | Chosen: what the child does first changes, and the place stays theirs |

| With one thing at a time | What the child sees |
|---|---|
| Accepted words | The goal, each explanation, then the example, one after the other: "Step 1 of 4" |
| A question, step 1 of 2 | The question, the help that came for it and the tip, then "Go on" |
| A question, step 2 of 2 | The same question, the pieces of the place, and the button of the place |
| "Something else" | What is not an answer: "I don't know" where it is not a piece, "Help me first", "Read the explanation again". Closed until it is touched |
| Put away | Where to work, the languages, the number of the answer |
| Never put away | The way out, "Talk to someone", what to do when something looks wrong, what adults can read |

## Listen

At the top of every place, next to how the lesson is seen. Decisions: [ADR 0068](../adr/0068-the-voice-of-the-device-reads-what-is-written.md),
[ADR 0070](../adr/0070-a-voice-of-our-own-chosen-by-measure.md).

| Structure | Verdict |
|---|---|
| A small loudspeaker next to each sentence and each piece | Rejected: eight more buttons, and some of them on a piece that is also touched to answer |
| One button that reads the page in its order, and marks the words that are heard | Chosen: the child follows with their eyes, and a touch on a piece still means one thing |

| State | What the child sees |
|---|---|
| No voice of this device | The same button: a voice of ours reads. A second button for it would ask a child which computer speaks |
| Ready | A loudspeaker and "Listen" |
| Reading | A square and "Stop". The words that are heard have a yellow background and a line under them |
| Something changed, or "Stop" | Silence at once, and "Listen" again. It starts from the top |
| The voice of the device says nothing | Ours reads instead, from the same words |
| No voice at all | "This voice does not work right now. Try again, or ask an adult to read with you." |

Next to it, "Voice and speed". Decision: [ADR 0069](../adr/0069-a-speed-follows-the-child-a-voice-stays-on-the-device.md).

| Structure | Verdict |
|---|---|
| A window of settings: a list, a slider, "Try", "Save" | Rejected: four gestures to compare two voices, and the lesson is hidden |
| A strip of paper under the buttons, where each button speaks when it is touched | Chosen: to hear is to choose, and the lesson stays below |

| State | What the child sees |
|---|---|
| Closed | One button. With one voice only, or with ours, it says "Speed" |
| Open | The voices with a number, six at most, then "Slowly", "As usual", "Faster". The button that opened the strip does not move |
| A touch | One sentence with that voice and that speed. The lesson that was being read stops |
| Not kept | "We are not sure that this is kept for next time", as for the letters |

What is read: the slip, the names of the pieces, the help, the tip of the teacher, the ways to explain a choice, and "I don't know". On paper, somebody reads.

## Try the microphone

Next to "Voice and speed", and only when an adult opened it for this child. Decision: [ADR 0071](../adr/0071-a-yes-to-the-microphone-is-asked-again-while-it-is-open.md).

| Structure, for the child | Verdict |
|---|---|
| A grey button that says "Ask an adult" when it is closed | Rejected: a child would ask for it at each lesson, and nothing in the lesson needs it |
| No button while it is closed. When it is open, one button, and a strip of paper where a bar moves | Chosen: the child sees that they are heard before anybody asks them to speak |

| State | What the child sees |
|---|---|
| Nobody allowed it, or nobody can tell | Nothing |
| Ready | A microphone and "Try the microphone" |
| Asking | A square and "Stop the microphone", and that the browser can ask too |
| Open | "Say something.", then "It works: the microphone hears you." Five steps that grow fill at once and empty one at a time: a short word would be gone before an eye sees it |
| Always with them | "Nothing is recorded, and nothing leaves this page." |
| An adult took it back | The button goes, and "An adult closed the microphone. You can do the whole lesson without it." The keyboard goes to this sentence if it was on the button |
| No certain yes | "We cannot check now that an adult said yes, so the microphone is closed. Try again." |
| The browser, the device or the address refuses | One sentence for each, and the lesson goes on |
| Thirty seconds, or the child stops | The first button again, without a word |

| Structure, for the adult, on the start page | Verdict |
|---|---|
| A switch next to the name, in the row that opens a child | Rejected: a switch does not say what it opens, and it is beside a button that is touched each day |
| A part of its own: what happens to the sound, then one line for each child, with a sentence and one button that says what it does | Chosen: "Can be tried. Opened by you, January 2, 2027", then "Close the microphone of Leo" |

When the page does not know, it says so and shows no button. It never says "closed" for a microphone that could be open.

## Say the answer

Under the pieces, in the three places, and only when an adult said yes to this. Decision: [ADR 0072](../adr/0072-what-a-child-says-becomes-one-of-four-answers.md).

| Structure | Verdict |
|---|---|
| A microphone at the top, next to "Listen" | Rejected: far from the pieces that are named, and next to a trial that looks the same and does something else |
| A strip under the pieces, with its own border: the button, what was understood, "Yes" and "No" | Chosen: it reads as another way to give the same answer, and the pieces stay above |

| State | What the child sees |
|---|---|
| Nobody allowed it, or nobody can tell | Nothing. With a yes to try only, "Try the microphone" and nothing here |
| Ready | "Hold and say your answer", that two touches do the same, what can be said, and that somebody can be talked to |
| Asking | That the browser can ask too. Who let go of the button to answer it is not cut: another touch ends |
| Open | "The microphone is open. Say your answer.", a square and "I have said it", five steps that move. "Listen" is silent |
| Understanding | "One moment…" |
| Understood | "I heard: 1/3 of the first strip", with the same words as next to the piece. "Yes, this is my answer" or "No". Nothing is chosen above, and the lesson knows nothing yet |
| No | "Say it again, or touch your answer." The keyboard is on the button |
| Something else | "I did not understand an answer. That happens, and it is not a mistake." Never what the computer believed to hear |
| No sound | "I heard no sound. Come closer to the microphone". Nothing left the page |
| The service is down, slow or strange | "This does not work right now. Your answer was not given." |
| An adult took it back | The strip goes, with the same sentence as for the trial. What was being understood is thrown away |
| Six seconds | It ends alone, and what was said is understood |
| The page is hidden or left, or another question comes | It closes, and nothing is sent or kept |

By key: Enter or Space begins, and ends. By touch: 56 pixels high, and it does not shrink while it is held. On paper: nothing, because a sheet does not listen.

The adult answers another question than for the trial, with another button: "Let Leo say their answers". The page says before it that the sound leaves the page, where it goes, and that nobody is warned
if the child says something else. "Only let Leo try the microphone" goes back.

## Something looks wrong

At the bottom of every place. Decision: [ADR 0067](../adr/0067-a-child-says-that-something-looks-wrong.md).

| Structure | Verdict |
|---|---|
| A window over the page, with a list of problems | Rejected: it hides what looks wrong, and a child has to find the way out |
| A slip of paper that opens under its button, the question still there above | Chosen: the child can look again before they say |

| State | What the child sees |
|---|---|
| Closed | One button, "Something looks wrong". The next question closes it again |
| Open | Who can read it, four sentences, then "Is it about you, and not about this page?" with "Talk to someone". Nothing is sent yet |
| Sending | "One moment…". The other sentences do nothing |
| Kept | "It is kept", who can read it, and that the lesson can go on. The keyboard is there |
| Not sure | "Show this page to an adult", and the four sentences stay |
| No lesson, or a lesson that cannot be shown | The former sentence, without a button: no question can be named |

## Rules to keep

- Before a difficulty, no strip and no pizza of a question is cut: the drawing would be the answer.
- Two strips have the same length and start at the same place. The width of a part comes from the number, never from a style.
- The page draws what the server observed. It does not compare the numbers itself.
- Asking for help is never described as a mistake, and its price is written before the touch.
- What a child says is never called right or wrong. The four answers look the same, and the page says that they are kept.
- The child reads at each question that the adults of their family can see the answers. Nothing is shown to an adult that the
  page did not announce.
- The tip of a teacher comes with the strips and never before: the answer would no longer be found without help.
- After a gesture, the keyboard continues on the slip of paper that says what happened.
- A pizza is compared as a strip, and the page says so.

## Known limits

- "Listen" reads the words of the lesson, not the names of the other buttons, and it is on the lesson page only.
- While it reads, the page does not follow: on a phone, the marked words can be under the edge of the screen.
- The page of the lesson learns that the microphone was opened when it is loaded again. That it was closed, it learns within about a second while the microphone is open.
- "Another way to say it" is not understood: only the answers of the question, in the language of the page.
- What was understood can be wrong: this is why the child confirms it. A child who cannot read it can touch "Listen" first, but "Listen" does not read this sentence.
- Larger letters are for the lesson only. On the other pages of a child, the browser sets the size.
- After "Go on without saying", a new visit asks how they chose once more.
- Touching "Go on" twice too fast skips the pieces, never a question.
- The help is a drawing. Its text gives the number of parts, not which piece is longer.
- "Something looks wrong" is for the lesson only. Before a lesson, and on the other pages, the child shows the page to an adult.
- Nobody is called when a child says that something looks wrong. An adult sees it when they open "What was done".

## Not checked

A child, a teacher, a real screen reader, a real phone, zoom at 200 percent, right to left. The lesson page is not made to be printed: the [worksheet](worksheet.md) is.

## A question of the child

Under the lesson, next to "Something looks wrong". Code: `apps/web/src/features/question/`, `apps/web/src/design/bench/question.css`.
Why: [ADR 0074](../adr/0074-what-a-child-writes-is-read-for-danger-first.md).

| Structure | Verdict |
|---|---|
| A conversation with bubbles, that stays on the page | Rejected: it looks like somebody who listens, and shows to the next person what was written |
| One note at a time, that is empty again after its answer | Chosen: a question, an answer, and back to the strips |

| State | What the child sees |
|---|---|
| Closed | "Ask a question" |
| Open | What happens to their words, before the field. 200 letters at most, and the browser does not send them to a corrector |
| Nothing written | "Write your question first.", and the field |
| Leaving | "One moment…". A second touch does nothing |
| A usual question | Its written answer, and an empty field |
| Another one | "This page does not know that one." |
| Sad | The same, and the way to "Talk to someone" |
| Danger | The note goes away with the words. It is not their fault, if the person in charge was told or not, and the numbers. "Hide this" closes all of it |
| No clear answer | The question stays, it can leave again, and the way to talk is next to it |
| An adult | Only a child can ask here |

On paper there is no note: an adult is there.
