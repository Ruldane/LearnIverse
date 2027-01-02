import type { Kept } from '../api/documents'
import type { Import } from '../api/web'

export type Completed = Extract<Import, { state: 'completed' }>

/** What one address says about one document. The same file can come from two addresses. */
export interface Source {
  address: string
  first: Completed
  last: Completed
  /** What the same address gave after it: this document is not what the site shows any more. */
  newer: Completed | undefined
  /** The document that it gave before this one. */
  older: string | undefined
  /** The site is being asked again. */
  waits: boolean
}

/** Written as the browser writes it: capitals in the name of a site are not another place. */
const placeOf = (address: string) => URL.parse(address)?.href ?? address
export const samePlace = (one: string, other: string) => placeOf(one) === placeOf(other)

const isCompleted = (one: Import): one is Completed => one.state === 'completed'

/** Without the documents that were erased since the addresses were read: the server forgets both together. */
export function stillKept(imports: readonly Import[], pages: readonly Kept[]): Import[] {
  const ids = new Set(pages.map(({ id }) => id))
  return imports.filter((one) => !isCompleted(one) || ids.has(one.document_id))
}

/** What this address gave and that is still kept, the newest first, as the server tells it. */
export const gaveBefore = (imports: readonly Import[], address: string) =>
  imports.filter(isCompleted).filter((one) => samePlace(one.address, address))

/**
 * For each document, one line for each address that it comes from. A page can go back to what it was: the last
 * answer says which version is the one of today. The addresses are read once, whatever their number.
 */
export function sourcesOf(imports: readonly Import[]): Map<string, Source[]> {
  const places = new Map<string, Completed[]>()
  const waiting = new Set<string>()
  for (const one of imports) {
    const place = placeOf(one.address)
    if (isCompleted(one)) places.set(place, [...(places.get(place) ?? []), one])
    else if (one.state !== 'failed') waiting.add(place)
  }
  const sources = new Map<string, Source[]>()
  for (const [place, given] of places) {
    // The newest first, so the first one that is met is the last day of its document.
    const versions = new Map<string, { first: Completed; last: Completed }>()
    for (const one of given)
      versions.set(one.document_id, {
        first: one,
        last: versions.get(one.document_id)?.last ?? one,
      })
    const ids = [...versions.keys()]
    for (const [id, days] of versions) {
      const at = ids.indexOf(id)
      const source = {
        address: days.last.address,
        ...days,
        newer: at > 0 ? given[0] : undefined,
        older: ids[at + 1],
        waits: waiting.has(place),
      }
      sources.set(id, [...(sources.get(id) ?? []), source])
    }
  }
  return sources
}

/** The questions to this address that gave nothing. */
export const failedAt = (imports: readonly Import[], address: string) =>
  imports
    .filter((one) => one.state === 'failed' && samePlace(one.address, address))
    .map(({ id }) => id)

/** What an answer that just came means for the folder. */
export type News = 'came' | 'same' | 'other'

/** `waited`: the questions that had no answer the last time. */
export function newsOf(imports: readonly Import[], waited: readonly string[]): News | undefined {
  const done = imports.filter(isCompleted).find(({ id }) => waited.includes(id))
  if (!done) return undefined
  const [before] = gaveBefore(imports, done.address).filter(({ id }) => id !== done.id)
  if (!before) return 'came'
  return before.document_id === done.document_id ? 'same' : 'other'
}

/** An older version lies right after the newer one. No page is lost, whatever the addresses say. */
export function besideEachOther(pages: readonly Kept[], sources: Map<string, Source[]>): Kept[] {
  const placed = new Set<Kept>()
  const known = new Map(pages.map((page) => [page.id, page]))
  const place = (page: Kept) => {
    if (placed.has(page)) return
    placed.add(page)
    for (const { older } of sources.get(page.id) ?? []) {
      const before = known.get(older ?? '')
      if (before) place(before)
    }
  }
  pages.filter(({ id }) => !sources.get(id)?.some(({ newer }) => newer)).forEach(place)
  pages.forEach(place)
  return [...placed]
}
