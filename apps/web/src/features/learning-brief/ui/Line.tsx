import { useId } from 'react'

/** The start of a sentence, and the choices that finish it. */
export function Line(props: {
  label: string
  value: string
  choices: readonly (readonly [value: string, name: string])[]
  /** Shown while nothing is chosen. Without it, something always is. */
  empty?: string
  choose: (value: string) => void
}) {
  const id = useId()
  return (
    <p className="line">
      <label htmlFor={id}>{props.label}</label>
      <select
        id={id}
        value={props.value}
        required
        onChange={(event) => props.choose(event.target.value)}
      >
        {props.empty !== undefined && <option value="">{props.empty}</option>}
        {props.choices.map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </select>
    </p>
  )
}
