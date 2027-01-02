import type { Speed, Telling } from './telling'

// Measured with three voices of Windows. Slow lasts 24 % longer in Chrome and 39 % in Edge, quick 10 % and 20 % less.
// Chrome does nothing at all with 1.25.
const RATE: Record<Speed, number> = { slow: 0.6, usual: 1, quick: 1.5 }

/** One passage, with a voice of this device. Gives back the way to silence. */
export function withTheDevice(
  text: string,
  voice: SpeechSynthesisVoice,
  speed: Speed,
  tell: Telling,
): () => void {
  const words = new SpeechSynthesisUtterance(text)
  // Without this, the browser takes the voice that it prefers, and it can be a remote one.
  words.voice = voice
  words.lang = voice.lang
  words.rate = RATE[speed]
  let started = false
  words.onstart = () => {
    started = true
    tell.starts()
  }
  // Some browsers list voices and end each sentence at once, without a sound.
  words.onend = () => (started ? tell.ends() : tell.fails())
  words.onerror = tell.fails
  speechSynthesis.speak(words)
  return () => speechSynthesis.cancel()
}
