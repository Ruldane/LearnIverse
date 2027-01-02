/** What the microphone hears, in five steps. Words say it too. */
export function Level({ level }: { level: number }) {
  return (
    <span className="level" data-level={level} aria-hidden="true">
      {[1, 2, 3, 4, 5].map((step) => (
        <span key={step} className={level >= step ? 'on' : undefined} />
      ))}
    </span>
  )
}

/** It becomes a square while it is open, like the loudspeaker: what a touch does now. */
export function Drawing({ open }: { open: boolean }) {
  return (
    <svg className="loudspeaker" viewBox="0 0 24 24" aria-hidden="true">
      {open ? (
        <rect x="6" y="6" width="12" height="12" rx="1.5" />
      ) : (
        <>
          <rect x="9" y="3" width="6" height="11" rx="3" />
          <path className="wave" d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3" />
        </>
      )}
    </svg>
  )
}
