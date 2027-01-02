/** One mark and one colour for each, so that they stay different in gray. */
const MARKS = ['M8 17h20', 'M18 7v20', 'M8 17h20M18 7v20', 'M9 8l18 18']
const COLOURS = ['#ffd15c', '#8fd0b0', '#f4a3b8', '#b9c6ff']

/** Papers on a red thread. At its end, the glass that looks for the next one, or a knot. */
export function Clues({ found, tied }: { found: number; tied: boolean }) {
  return (
    <div className={tied ? 'trail tied' : 'trail'} aria-hidden="true">
      {Array.from({ length: found }, (_, place) => (
        <svg className="clue" key={place} viewBox="0 0 36 34">
          <rect x="2" y="2" width="32" height="30" rx="2" fill={COLOURS[place % COLOURS.length]} />
          <path d={MARKS[place % MARKS.length]} />
        </svg>
      ))}
      <svg className="thread-end" viewBox="0 0 48 48">
        {tied ? (
          <path className="knot" d="M24 24q-20-16-18 0t18 0q20-16 18 0t-18 0l-10 18M24 24l10 18" />
        ) : (
          <>
            <path d="M29 29l14 14" strokeWidth="6" />
            <circle className="glass" cx="19" cy="19" r="14" />
            <path d="M12 17q2-6 8-6" />
          </>
        )}
      </svg>
    </div>
  )
}
