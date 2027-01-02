/** For a child who cannot read "Listen" yet. Its waves become a square while it speaks: what a touch does now. */
export function Loudspeaker({ on }: { on: boolean }) {
  return (
    <svg className="loudspeaker" viewBox="0 0 24 24" aria-hidden="true">
      {on ? (
        <rect x="6" y="6" width="12" height="12" rx="1.5" />
      ) : (
        <>
          <path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z" />
          <path className="wave" d="M15 9.2a4 4 0 0 1 0 5.6M17.6 6.6a7.6 7.6 0 0 1 0 10.8" />
        </>
      )}
    </svg>
  )
}
