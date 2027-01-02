# A voice to listen to the lesson

For an adult whose child does not see "Listen" at the top of a lesson.

The button appears when the device has a voice **of its own** for the language of the page. Many voices that a browser offers are not on the device: they send the text to a company. Learniverse never
uses them ([ADR 0068](../adr/0068-the-voice-of-the-device-reads-what-is-written.md)).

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
| Another browser on the same device | Some browsers list voices that they cannot use |
| The sound of the device, then "Listen" again | The page hears nothing itself: it only knows that the voice never began |
