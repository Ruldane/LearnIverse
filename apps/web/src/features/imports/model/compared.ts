export interface Compared {
  came: string[]
  went: string[]
}

/**
 * The lines of one text that the other does not hold, in their order. A line that only moved is in neither list. It
 * takes one look at each line, so a long page does not stop the browser.
 */
export function compared(before: string, after: string): Compared {
  return { came: missing(after, before), went: missing(before, after) }
}

/** A line that is twice here and once there is missing once. */
function missing(from: string, other: string): string[] {
  const there = new Map<string, number>()
  for (const line of other.split('\n')) there.set(line, (there.get(line) ?? 0) + 1)
  return from.split('\n').filter((line) => {
    const left = there.get(line) ?? 0
    if (left) there.set(line, left - 1)
    return !left
  })
}
