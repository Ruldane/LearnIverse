/** Where the four edges are, in hundredths of the picture as it is seen, from the left and the top. */
export interface Cut {
  left: number
  top: number
  right: number
  bottom: number
}

export type Edge = keyof Cut

export const EDGES: readonly Edge[] = ['left', 'right', 'top', 'bottom']
export const WHOLE: Cut = { left: 0, top: 0, right: 100, bottom: 100 }

/** What stays between two edges: enough to touch both. */
const LEAST = 10

/** An edge never leaves the picture and never crosses the other one. */
export function moved(cut: Cut, edge: Edge, to: number): Cut {
  const place = Math.round(to)
  const [low, high] =
    edge === 'left'
      ? [0, cut.right - LEAST]
      : edge === 'top'
        ? [0, cut.bottom - LEAST]
        : edge === 'right'
          ? [cut.left + LEAST, 100]
          : [cut.top + LEAST, 100]
  return { ...cut, [edge]: Math.min(high, Math.max(low, place)) }
}

/** One touch: the nearest edge comes there. */
export function touched(cut: Cut, x: number, y: number): Cut {
  const far = (edge: Edge) => Math.abs(cut[edge] - (edge === 'left' || edge === 'right' ? x : y))
  const edge = EDGES.reduce((best, other) => (far(other) < far(best) ? other : best))
  return moved(cut, edge, edge === 'left' || edge === 'right' ? x : y)
}

/** A quarter to the right: what was on the left is at the top. */
export const turned = ({ left, top, right, bottom }: Cut): Cut => ({
  left: 100 - bottom,
  top: left,
  right: 100 - top,
  bottom: right,
})

/** The paper that stays above and under a line that is cut out, for a height of 1. A fraction can stick out of its line. */
const MARGIN = 0.4

/** The strip of a line. Its place goes from 0 to 1, and the paper around it is as wide on the four sides. */
export function around(
  line: { left: number; top: number; width: number; height: number },
  across: number,
  down: number,
): Cut {
  const points = Math.max(1, line.height * down) * (1 + 2 * MARGIN)
  const middle = (line.top + line.height / 2) * 100
  const high = (points * 50) / down
  const aside = (Math.max(1, line.height * down) * MARGIN * 100) / across
  const inside = (place: number) => Math.min(100, Math.max(0, place))
  return {
    left: inside(line.left * 100 - aside),
    top: inside(middle - high),
    right: inside((line.left + line.width) * 100 + aside),
    bottom: inside(middle + high),
  }
}

/** A strip that is too long for the screen, in pieces. What is at the edge of one is in the next one too. */
export function folded(strip: Cut, pieces: number, twice: number): Cut[] {
  const wide = (strip.right - strip.left) / pieces
  return Array.from({ length: pieces }, (_, at) => ({
    ...strip,
    left: Math.max(strip.left, strip.left + wide * at - twice),
    right: Math.min(strip.right, strip.left + wide * (at + 1) + twice),
  }))
}

export const isWhole = (cut: Cut) => EDGES.every((edge) => cut[edge] === WHOLE[edge])
