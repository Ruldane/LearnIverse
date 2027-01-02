import { Captain } from '../harbour/Boat'

// In millimetres, on a sheet where the sea is 90 mm wide.
const WIDTH = 90
const ROW = 2
const PARCEL = { width: 25, height: 22 }

/** A boat to load with a pencil. Only lines, so that it prints everywhere, and so that a child can colour it. */
export function PaperBoat({ numbers, says }: { numbers: number[]; says: string }) {
  const rows = Math.ceil(numbers.length / ROW)
  const deck = Math.max(rows * (PARCEL.height + 1), 34) + 16
  return (
    <svg className="paper-boat" viewBox={`0 0 ${WIDTH} ${deck + 32}`} role="img" aria-label={says}>
      <path d={`M59 ${deck}V3`} strokeWidth="1.4" />
      <path d="M59 4l15 5-15 5z" />
      {numbers.map((number, place) => {
        const x = 5 + (place % ROW) * (PARCEL.width + 1)
        const y = deck - (rows - Math.floor(place / ROW)) * (PARCEL.height + 1)
        return (
          <g key={number} transform={`translate(${x} ${y})`}>
            <rect {...PARCEL} rx="1" />
            <path d="M0 7h7V0" />
            <text x="3.5" y="5.2">
              {number}
            </text>
          </g>
        )
      })}
      <g transform={`translate(-2 ${deck - 48.9}) scale(0.24)`} strokeWidth="3.5">
        <Captain />
      </g>
      <path d={`M2 ${deck}h86q-3 18-15 20H20q-14 0-18-20zM5 ${deck + 6}h80`} />
      <path d={`M1 ${deck + 26}${'q3.65-4 7.3 0t7.3 0'.repeat(6)}`} />
    </svg>
  )
}
