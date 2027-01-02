# A voice to listen to the lesson

For an adult whose child does not hear the lesson, or who wants another voice.

"Listen" is at the top of every lesson. It reads with a voice **of the device** when there is one for the language of the page. When there is none, a voice of Learniverse reads, made by the computer
where Learniverse runs. Many voices that a browser offers send the text to a company: they are never used ([ADR 0068](../adr/0068-the-voice-of-the-device-reads-what-is-written.md)).

## The voices of Learniverse

Made by [Piper](https://github.com/OHF-Voice/piper1-gpl), a free program, in the container `speaker`. Nothing of it goes to the Internet ([ADR 0070](../adr/0070-a-voice-of-our-own-chosen-by-measure.md)).

| Language | Voice | Recordings | License |
|---|---|---|---|
| English | `cori`, British | Cori Samuel, a reader of LibriVox, in the [Hi-Fi Multi-Speaker English TTS Dataset](https://www.openslr.org/109/) of NVIDIA | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| French | `siwis`, of France | The [SIWIS French Speech Synthesis Database](https://datashare.is.ed.ac.uk/handle/10283/2353), University of Edinburgh | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

The voices were trained by the Piper project on these recordings, and are used as they were published.

## See what the device has

In the page of Learniverse, open the tools of the browser with F12, then "Console", and paste this line. It sends nothing.

```js
speechSynthesis.getVoices().filter((voice) => voice.localService).map((voice) => `${voice.lang} ${voice.name}`)
```

Example output, on a Windows computer in French:

```text
['fr-FR Microsoft Hortense - French (France)', 'fr-FR Microsoft Julie - French (France)', 'fr-FR Microsoft Paul - French (France)']
```

An empty list just after the page opens can be too early: run the line once more.

## Add one

A voice of the device is used first, and it can be chosen.

| Device | Where (not run by us: the names can differ in your version) |
|---|---|
| Windows 11 | Settings, "Time & language", "Speech", "Manage voices", "Add voices". Then close the browser completely and open it again |
| macOS | System Settings, "Accessibility", "Spoken Content", "System voice", "Manage Voices" |
| iPhone, iPad | Settings, "Accessibility", "Spoken Content", "Voices" |
| Android | Settings, "Accessibility", "Text-to-speech output", then the settings of the engine, "Install voice data" |

Each one is a download from the maker of the device.

## Change the voice or the speed

"Voice and speed", next to "Listen". Each button says one sentence, and the last one that is touched reads the lesson. With a single voice, the button is "Speed".
The speed follows the child. The voice stays in this browser, for everybody who uses it: [ADR 0069](../adr/0069-a-speed-follows-the-child-a-voice-stays-on-the-device.md).

## The page says that the voice does not work

| What to try | Why |
|---|---|
| "Listen" again, a minute later | The container can be busy or starting |
| `docker compose ps speaker`, on the computer of Learniverse. Then `docker compose up --detach --wait speaker` | It has to say `healthy`. It needs up to 0.9 GB of memory |
| Another browser on the same device | Some browsers list voices that they cannot use |
| The sound of the device, then "Listen" again | The page hears nothing itself: it only knows that the voice never began |

## A child says their answers

On the start page, part "Microphone", an adult touches "Let Leo say their answers". On the page of the lesson, once it is loaded again, the child holds "Hold and say your answer", speaks, lets go, reads
what was understood, and says yes or no. The container `listener` only knows the answers of the question: "one third", "the first one", "the pizza with four friends", "I don't know". Nothing goes to the
Internet and nothing is kept ([ADR 0072](../adr/0072-what-a-child-says-becomes-one-of-four-answers.md)). Nobody is warned by what a child says there.

The same yes opens the microphone in [the studio](../design/studio.md), where the child says one of the three lines that are written. Ten seconds at most.

It was made with [Vosk](https://alphacephei.com/vosk/), a free program, and its small models for English and French, under the license [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).

## The page does not understand what a child says

| What the page says | What to try |
|---|---|
| "I did not understand an answer" | The language of the page is the one that is understood. The name of a piece, or "the first one", works better than a whole sentence |
| "I did not recognise one of the three lines" | The same. At least half of a line has to be said, in its order. To touch the line always works |
| "I heard no sound" | "Try the microphone", at the top: the bar has to move. Then the microphone that the browser uses, in its settings |
| "This does not work right now" | `docker compose ps listener`, on the computer of Learniverse. Then `docker compose up --detach --wait listener`. It has to say `healthy`, and needs 0.3 GB of memory |
| "This browser cannot open a microphone here" | The address has to begin with `https://`, or the page is opened on the computer of Learniverse itself |
