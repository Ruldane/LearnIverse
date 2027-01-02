/** Why the browser opened nothing. */
export type Refused = 'refused' | 'none' | 'impossible'

/** Starts to record, and returns how to end: the sound is in the memory of the page, in the format of the browser. */
export type StartRecording = () => () => Promise<Blob>

const BY_THE_BROWSER = ['NotAllowedError', 'SecurityError']
const TEN_TIMES_A_SECOND = 100

interface Tell {
  /** From 0, silence, to 5. */
  level: (now: number) => void
  /** It was unplugged, or the browser took it back. */
  gone: () => void
}

/** Open the microphone until `leaving`. Nothing is recorded, unless somebody calls what comes back. */
export async function openMicrophone(
  leaving: AbortSignal,
  tell: Tell,
): Promise<StartRecording | 'left' | Refused> {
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
  return () => record(stream)
}

/** The sound becomes a level here, and is written over ten times a second. */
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

function record(stream: MediaStream) {
  const pieces: Blob[] = []
  const recorder = new MediaRecorder(stream)
  recorder.ondataavailable = ({ data }) => void pieces.push(data)
  recorder.start()
  return () =>
    new Promise<Blob>((done) => {
      recorder.onstop = () => done(new Blob(pieces))
      recorder.stop()
    })
}
