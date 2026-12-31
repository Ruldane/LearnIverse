import type { ReactNode } from 'react'

/** Handwriting on ruled lines. Short sentences only: long cursive is hard to read. */
export function Answer({
  tone = 'pen',
  children,
}: {
  tone?: 'pen' | 'wrong'
  children: ReactNode
}) {
  return (
    <p className={`answer ruled ${tone}`}>
      <span>{children}</span>
    </p>
  )
}
