/** Divisible by every number of parts from 2 to 12, except 11. */
const LENGTH = 2520

/** A strip of paper. Every strip has the same length on the page. Whole when `parts` is not given. */
export function Strip({ parts }: { parts?: number }) {
  const edges = Array.from({ length: (parts ?? 1) - 1 }, (_, place) => place + 1)
  return (
    <svg
      className="strip"
      viewBox={`0 0 ${LENGTH} 10`}
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <rect className="paper" width={LENGTH} height="10" />
      {parts && <rect className="taken" width={LENGTH / parts} height="10" />}
      {parts &&
        edges.map((edge) => (
          <path key={edge} className="cut" d={`M${(edge * LENGTH) / parts} 0v10`} />
        ))}
    </svg>
  )
}
