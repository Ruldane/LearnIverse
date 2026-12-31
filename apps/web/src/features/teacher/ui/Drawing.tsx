import type { ReactNode } from 'react'

const FACE = (
  <>
    <path d="M40 50v3M56 50v3" strokeWidth="4" />
    <path d="M41 62q7 6 14 0" />
  </>
)

const DRAWINGS: Record<string, ReactNode> = {
  // An eraser, with crumbs.
  bo: (
    <>
      <path className="full" d="M20 36q0-8 8-8h40q8 0 8 8v36q0 8-8 8H28q-8 0-8-8z" />
      <path className="red" d="M20 40h56" />
      {FACE}
      <path d="M12 88h1M24 91h1M83 86h1M74 91h1" strokeWidth="4" />
    </>
  ),
  // A ruler, with its marks.
  lina: (
    <>
      <path className="full" d="M28 6h40v84H28z" />
      <path className="red" d="M28 16h10M28 26h7M28 36h10M28 46h5M28 76h10M28 84h7" />
      {FACE}
    </>
  ),
  // A pencil, and the line that it is drawing.
  pico: (
    <>
      <path className="full" d="M32 32 48 6l16 26v44H32z" />
      <path d="M32 32q8 6 16 0 8 6 16 0M43 14h10" />
      <path className="red" d="M32 76h32v8q0 6-6 6H38q-6 0-6-6z" />
      {FACE}
      <path d="M74 88q6-10 9 0t9-2" />
    </>
  ),
}

/** Nothing for a teacher that has no drawing yet: the name is always written next to it. */
export function Drawing({ of }: { of: string }) {
  return (
    <svg viewBox="0 0 96 96" aria-hidden="true">
      {DRAWINGS[of]}
    </svg>
  )
}
