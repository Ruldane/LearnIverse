import { useId, type ReactNode } from 'react'

/** One numbered question of a sheet. The number hangs in the margin. */
export function Exercise(props: { number: number; question: string; children: ReactNode }) {
  const heading = useId()
  return (
    <section className="exercise" aria-labelledby={heading}>
      <span className="number" aria-hidden="true">
        {props.number}
      </span>
      <h2 id={heading}>{props.question}</h2>
      {props.children}
    </section>
  )
}
