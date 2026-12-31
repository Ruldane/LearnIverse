export const PAPERS = { a4: 'A4', letter: 'Letter' } as const

export type Paper = keyof typeof PAPERS

// Where the usual paper is Letter, from the paper sizes of the Unicode CLDR. Everywhere else, A4.
const LETTER = 'BZ CA CL CO CR GT MX NI PA PH PR SV US VE'.split(' ')

/** The address wins, then the country of the first language of the browser. */
export function choosePaper(search: string, preferred: readonly string[]): Paper {
  const asked = new URLSearchParams(search).get('paper') ?? ''
  if (Object.hasOwn(PAPERS, asked)) return asked as Paper
  const country = /-([a-z]{2})\b/i.exec(preferred[0] ?? '')?.[1]?.toUpperCase()
  return country && LETTER.includes(country) ? 'letter' : 'a4'
}
