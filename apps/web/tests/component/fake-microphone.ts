import { vi } from 'vitest'

/** A microphone that hears what the test says. A real one, with a real browser, is in the other tests. */
export function microphone({ when, lasts = 1 }: { when?: Promise<unknown>; lasts?: number } = {}) {
  let loud = 0
  const tracks: { live: boolean; onended?: (() => void) | undefined; stop: () => void }[] = []
  const asked: unknown[] = []
  let closed = 0
  /** When each recording began, and when it ended. */
  const recorded: string[] = []
  const getUserMedia = vi.fn(async (wish: unknown) => {
    asked.push(wish)
    await when
    const track = {
      live: true,
      onended: undefined as (() => void) | undefined,
      stop: () => void (track.live = false),
    }
    tracks.push(track)
    return { getTracks: () => [track], getAudioTracks: () => [track] }
  })
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia } })
  vi.stubGlobal(
    'AudioContext',
    class {
      resume = () => Promise.resolve()
      createMediaStreamSource = () => ({ connect: () => undefined })
      createAnalyser = () => ({
        fftSize: 1024,
        getFloatTimeDomainData: (data: Float32Array) => void data.fill(loud),
      })
      close = () => Promise.resolve(void closed++)
    },
  )
  vi.stubGlobal(
    'MediaRecorder',
    class {
      state = 'inactive'
      ondataavailable?: (event: { data: Blob }) => void
      onstop?: () => void
      stream: { getTracks: () => { live: boolean }[] }
      constructor(stream: { getTracks: () => { live: boolean }[] }) {
        this.stream = stream
      }
      start() {
        this.state = 'recording'
        recorded.push('began')
      }
      stop() {
        this.state = 'inactive'
        const live = this.stream.getTracks().some((track) => track.live)
        recorded.push(live ? 'ended' : 'too late')
        this.ondataavailable?.({ data: new Blob(['what was said']) })
        this.onstop?.()
      }
    },
  )
  vi.stubGlobal(
    'OfflineAudioContext',
    class {
      rate: number
      constructor(...[, , rate]: [number, number, number]) {
        this.rate = rate
      }
      decodeAudioData = async (content: ArrayBuffer) => {
        if (new TextDecoder().decode(content) !== 'what was said') throw new Error('strange')
        const heard = Float32Array.from([0, 0.5, -1, 2, ...Array<number>(this.rate * lasts)])
        return Promise.resolve({ getChannelData: () => heard.fill(0, 4) })
      }
    },
  )
  return {
    asked,
    tracks,
    recorded,
    open: () => tracks.filter(({ live }) => live).length,
    /** How many times the sound stopped being read. */
    closed: () => closed,
    speak: (strength: number) => void (loud = strength),
    unplug: () => tracks.at(-1)?.onended?.(),
  }
}

export function noMicrophone(fault?: string) {
  const value = fault && {
    getUserMedia: () => Promise.reject(new DOMException('no', fault)),
  }
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value })
}
