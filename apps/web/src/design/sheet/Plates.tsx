/** A fair share after one round: one thing on each plate, and what is left beside them. */
export function Plates({
  plates,
  beside,
  label,
}: {
  plates: number
  beside: number
  label: string
}) {
  const WIDE = 64
  const row = Math.min(beside, Math.max(plates, 1) * 2)
  const width = plates * WIDE
  const step = width / row
  const height = WIDE + Math.ceil(beside / row) * step
  return (
    <svg className="plates" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
      {Array.from({ length: plates }, (_, place) => (
        <g key={place} transform={`translate(${(place + 0.5) * WIDE} ${WIDE / 2})`}>
          <circle className="plate" r="28" />
          <circle className="biscuit" r="11" />
        </g>
      ))}
      {Array.from({ length: beside }, (_, place) => (
        <circle
          key={place}
          className="biscuit"
          r="11"
          cx={((place % row) + 0.5) * step}
          cy={WIDE + (Math.floor(place / row) + 0.5) * step}
        />
      ))}
    </svg>
  )
}
