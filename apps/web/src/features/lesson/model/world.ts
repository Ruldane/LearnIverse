/** The places where the same lesson is done. The server does not know which one: it only judges. */
export const WORLDS = ['mat', 'harbour'] as const
export type World = (typeof WORLDS)[number]

/** From the address of the page. The mat, when it says nothing that we know. */
export const worldOf = (search: string): World => {
  const asked = new URLSearchParams(search).get('world')
  return WORLDS.find((world) => world === asked) ?? 'mat'
}

/** What keeps the place in an address, after the language. */
export const keeping = (world: World) => (world === 'mat' ? '' : `&world=${world}`)
