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

export const isWhole = (cut: Cut) => EDGES.every((edge) => cut[edge] === WHOLE[edge])
