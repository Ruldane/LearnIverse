/** As many as one row of the deck holds. */
const ROW = 4

/** One colour and one mark for each, so that they stay different in gray. */
const COLOURS = ['#ffd15c', '#f4a3b8', '#8fd0b0', '#b9c6ff']
const MARKS = ['M6 17h26', 'M19 4v26', 'M6 17h26M19 4v26', 'M6 6l26 22']

/** A boat, its captain, and the parcels on its deck. What it says is written next to it. */
export function Boat({ parcels, leaving }: { parcels: number; leaving: boolean }) {
  return (
    <svg
      className={leaving ? 'boat-drawing leaving' : 'boat-drawing'}
      viewBox="0 0 420 300"
      aria-hidden="true"
    >
      <g className="afloat">
        <path d="M236 206V28" strokeWidth="6" />
        {leaving ? (
          <path className="sail" d="M246 36q92 46 88 132h-88zM226 52q-58 40-62 112h62z" />
        ) : (
          <path className="sail" d="M236 30l46 15-46 15z" />
        )}
        {Array.from({ length: parcels }, (_, place) => (
          <Parcel key={place} place={place} />
        ))}
        <Captain />
        <path className="hull" d="M28 204h364q-14 74-74 74H104q-56 0-76-74z" />
        <path className="band" d="M39 226h344" />
        <path d="M120 250h.1M160 250h.1M200 250h.1" strokeWidth="12" />
      </g>
      <path className="wave" d={`M0 282${'q15-14 30 0t30 0'.repeat(7)}`} />
    </svg>
  )
}

function Parcel({ place }: { place: number }) {
  const [x, y] = [64 + (place % ROW) * 41, 170 - Math.floor(place / ROW) * 35]
  return (
    <g className="parcel" transform={`translate(${x} ${y})`}>
      <rect width="38" height="34" rx="3" fill={COLOURS[place % COLOURS.length]} />
      <path d={MARKS[place % MARKS.length]} />
    </g>
  )
}

/** A snail: it carries its house, and it is never in a hurry. */
export function Captain() {
  return (
    <g className="captain">
      <path className="skin" d="M268 204q-4-22 26-20h34q14-2 14-22 0-14 12-14t13 15q0 40-38 41z" />
      <circle className="shell" cx="300" cy="170" r="27" />
      <path d="M300 170q0-9 8-8 10 3 6 14-7 13-21 7-14-10-5-25" />
      <path d="M350 150l-5-17M361 150l6-16" />
      <path className="cap" d="M340 150q14-16 30 0z" />
      <path d="M345 132h.1M367 133h.1M358 160h.1" strokeWidth="7" />
      <path d="M352 169q6 5 11 0" />
    </g>
  )
}
