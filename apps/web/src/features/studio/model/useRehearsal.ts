import { useState } from 'react'

import type { Scene } from '../api/scenes'

interface Rehearsal {
  scene: Scene
  /** For each passage, the place of the line that was said. */
  said: readonly (number | undefined)[]
  /** The passage that is played. Null when the curtain is down. */
  at: number | null
}

const from = (scene: Scene): Rehearsal => ({ scene, said: scene.turns.map(() => undefined), at: 0 })

/** One conversation, in the memory of the page and nowhere else. */
export function useRehearsal() {
  const [now, setNow] = useState<Rehearsal>()
  // How many gestures: after the first one, the keyboard follows what changes.
  const [moves, setMoves] = useState(0)
  const move = (next: Rehearsal | undefined) => {
    setNow(next)
    setMoves(moves + 1)
  }
  const put = (place: number, line: number | undefined) =>
    now && move({ ...now, said: now.said.with(place, line), at: place })
  /** The first passage without a line. None: the conversation is whole. */
  const next = now?.said.indexOf(undefined) ?? -1

  return {
    now,
    moves,
    last: next < 0,
    choose: (scene: Scene) => move(from(scene)),
    say: (line: number) => now && now.at !== null && put(now.at, line),
    goOn: () => now && move({ ...now, at: next < 0 ? null : next }),
    /** This passage only. The others stay. */
    playAgain: (place: number) => put(place, undefined),
    restart: () => now && move(from(now.scene)),
    leave: () => move(undefined),
  }
}
