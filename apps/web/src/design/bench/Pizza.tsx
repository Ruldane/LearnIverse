/** A whole pizza. How it is shared is written next to it, never drawn here. */
export function Pizza() {
  return (
    <svg className="pizza" viewBox="0 0 100 100" aria-hidden="true">
      <circle className="crust" cx="50" cy="50" r="46" />
      <circle className="sauce" cx="50" cy="50" r="38" />
      <path
        className="leaf"
        d="M36 30q8-6 12 2-8 6-12-2M62 58q9-4 11 5-9 4-11-5M34 64q3-9 11-5-3 9-11 5"
      />
      <path className="olive" d="M62 34h.1M50 50h.1M56 74h.1M27 47h.1" />
    </svg>
  )
}
