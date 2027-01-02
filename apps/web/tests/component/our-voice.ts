import { act } from '@testing-library/react'
import { vi } from 'vitest'

/** The player of the browser, that plays when the test says so. Real sounds are heard by the tests in a real browser. */
export function player() {
  const made: Sound[] = []
  let refuses = false
  class Sound {
    playbackRate = 1
    address = ''
    paused = true
    onplaying?: () => void
    onended?: () => void
    onerror?: () => void
    constructor() {
      made.push(this)
    }
    get src() {
      return this.address
    }
    /** As browsers do: a new sound starts at the usual speed. */
    set src(address) {
      this.address = address
      this.playbackRate = 1
    }
    play() {
      if (refuses) return Promise.reject(new DOMException('no', 'NotAllowedError'))
      this.paused = false
      return Promise.resolve()
    }
    pause() {
      this.paused = true
    }
  }
  vi.stubGlobal('Audio', Sound)
  let count = 0
  const erased: string[] = []
  Object.assign(URL, {
    createObjectURL: () => `blob:${String(++count)}`,
    revokeObjectURL: (address: string) => void erased.push(address),
  })
  const now = () => made.at(-1)
  /** What was received reaches the player after a turn of the browser. */
  const ready = () => vi.waitFor(() => (now()?.src ? now() : Promise.reject(new Error('silent'))))
  return {
    made,
    erased,
    ready,
    playing: () => made.filter(({ paused }) => !paused).length,
    refuse: () => (refuses = true),
    begins: async () => {
      await ready()
      act(() => now()?.onplaying?.())
    },
    ends: () => act(() => now()?.onended?.()),
    fails: () => act(() => now()?.onerror?.()),
  }
}
