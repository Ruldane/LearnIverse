import { vi } from 'vitest'

/** A microphone that hears what the test says. A real one, with a real browser, is in the other tests. */
export function microphone({ when }: { when?: Promise<unknown> } = {}) {
  let loud = 0
  const tracks: { live: boolean; onended?: (() => void) | undefined; stop: () => void }[] = []
  const asked: unknown[] = []
  let closed = 0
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
  return {
    asked,
    tracks,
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
