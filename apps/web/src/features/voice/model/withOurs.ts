import type { Speed, Telling } from './telling'

// The time that the voices of Windows take, on average, at the same three speeds. The voice does not become deeper.
const RATE: Record<Speed, number> = { slow: 0.75, usual: 1, quick: 1.25 }

/** One passage, with the sound that our own voice made. Gives back the way to silence. */
export function withOurs(sound: Promise<Blob | null>, speed: Speed, tell: Telling): () => void {
  const player = new Audio()
  let address = ''
  let over = false
  const leave = () => {
    over = true
    player.pause()
    URL.revokeObjectURL(address)
  }

  async function play() {
    const made = await sound
    if (over) return
    if (!made) return tell.fails()
    address = URL.createObjectURL(made)
    player.src = address
    // After the address: a new one gives back the usual speed.
    player.playbackRate = RATE[speed]
    await player.play()
  }

  player.onplaying = tell.starts
  player.onended = () => {
    leave()
    tell.ends()
  }
  player.onerror = tell.fails
  play().catch(tell.fails)
  return leave
}
