import { useId } from 'react'

/** A line that ends with a day, or with none. Days are those of the server, in UTC. */
export function DayLine(props: {
  label: string
  /** `2027-01-12`, or empty. */
  value: string
  choose: (day: string) => void
}) {
  const id = useId()
  return (
    <p className="line">
      <label htmlFor={id}>{props.label}</label>
      <input
        id={id}
        type="date"
        value={props.value}
        min={new Date().toISOString().slice(0, 10)}
        onChange={(event) => props.choose(event.target.value)}
      />
    </p>
  )
}
