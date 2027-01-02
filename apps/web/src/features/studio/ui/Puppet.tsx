import type { ReactNode } from 'react'

/** What tells one conversation from another. Nothing says an age, a country, a girl or a boy. */
const THINGS: Record<string, ReactNode> = {
  // A book.
  library: (
    <path className="thing" d="M78 74q10-6 18 0 8-6 18 0v24q-10-6-18 0-8-6-18 0zM96 74v24" />
  ),
  // A card with a shape.
  class: (
    <>
      <path className="thing" d="M80 68h30v34H80z" />
      <path className="full" d="M88 78h14v14H88z" />
    </>
  ),
  // A ball.
  game: (
    <>
      <circle className="thing" cx="96" cy="86" r="17" />
      <path d="M80 81q16 9 32 0M96 69q-9 17 0 34" />
    </>
  ),
}

/** A sock with two buttons for eyes, so that nobody takes it for a person. */
export function Puppet({ of }: { of: string }) {
  return (
    <svg className="puppet" viewBox="0 0 120 120" aria-hidden="true">
      <path className="sock" d="M30 120V58q0-36 32-36 30 0 30 24 0 16-20 18-8 1-8 12v44z" />
      <path className="cuff" d="M30 104h34M30 112h34" />
      <path className="mouth" d="M91 48q-14 8-30 6" />
      <circle className="eye" cx="56" cy="37" r="6" />
      <path d="M53 34l6 6M59 34l-6 6" />
      <path className="wool" d="M40 26l-6-9M49 22l-3-10M60 21l1-11" />
      {THINGS[of]}
    </svg>
  )
}
