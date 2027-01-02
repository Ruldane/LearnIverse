/** Why the browser opened nothing. */
export type Refused = 'refused' | 'none' | 'impossible'

const BY_THE_BROWSER = ['NotAllowedError', 'SecurityError']
const TEN_TIMES_A_SECOND = 100

interface Tell {
  /** From 0, silence, to 5. */
  level: (now: number) => void
  /** It was unplugged, or the browser took it back. */
  gone: () => void
}

/** Open the microphone until `leaving`. The sound becomes a level here, and is written over ten times a second. */
export async function openMicrophone(
  leaving: AbortSignal,
  tell: Tell,
): Promise<'open' | 'left' | Refused> {
  // Missing where the address is not safe, whatever the types say.
  const devices = navigator.mediaDevices as MediaDevices | undefined
  if (!devices) return 'impossible'
  let stream: MediaStream
  try {
    stream = await devices.getUserMedia({ audio: true })
  } catch (fault) {
    return fault instanceof DOMException && BY_THE_BROWSER.includes(fault.name) ? 'refused' : 'none'
  }
  const silence = () => stream.getTracks().forEach((track) => track.stop())
  if (leaving.aborted) {
    silence()
    return 'left'
  }
  leaving.addEventListener('abort', silence, { once: true })
  stream.getAudioTracks().forEach((track) => (track.onended = tell.gone))
  measure(stream, leaving, tell.level)
  return 'open'
}

function measure(stream: MediaStream, leaving: AbortSignal, level: Tell['level']) {
  const context = new AudioContext()
  const reader = context.createAnalyser()
  const heard = new Float32Array(reader.fftSize)
  context.createMediaStreamSource(stream).connect(reader)
  void context.resume()
  const reading = window.setInterval(() => {
    reader.getFloatTimeDomainData(heard)
    level(levelOf(heard))
  }, TEN_TIMES_A_SECOND)
  leaving.addEventListener(
    'abort',
    () => {
      clearInterval(reading)
      void context.close()
    },
    { once: true },
  )
}

/** An ear hears ratios: one step for 8 decibels. 0 is under a whisper, 5 is a loud voice. */
function levelOf(sound: Float32Array) {
  const strength = Math.sqrt(sound.reduce((sum, one) => sum + one * one, 0) / sound.length)
  return Math.min(5, Math.max(0, Math.round((20 * Math.log10(strength) + 50) / 8)))
}
