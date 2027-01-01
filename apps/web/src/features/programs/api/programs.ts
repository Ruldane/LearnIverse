import { ask, has } from '../../../shared/api/ask'
import type { Locale } from '../../../shared/i18n/locale'

const RELATIONS = ['exact', 'broader', 'narrower', 'related'] as const
const LABELS = ['found', 'verified', 'to_look_at_again'] as const
const KINDS = ['program', 'guidance'] as const

export interface Source {
  title: string
  authority: string
  url: string
  kind: (typeof KINDS)[number]
  languages: string[]
}

export interface Passage {
  /** As the source writes it, like `section`, in `language`. */
  grade: string
  language: string
  relation: (typeof RELATIONS)[number]
  section: string
  page: number | null
  url: string
  says: string
  label: (typeof LABELS)[number]
  source: Source & { read_on: string }
}

export interface Territory {
  jurisdiction: string
  passages: Passage[]
  not_read: Source[]
}

/** Null when there is no exact answer of the API: half an answer could say that a school asks for nothing. */
export async function readPrograms(locale: Locale, signal: AbortSignal) {
  const address = `/api/v1/programs/compare_unit_fractions?locale=${locale}`
  const body = await ask(address, { signal, cache: 'no-store' })
  return isList(body, isTerritory) ? body : null
}

const isList = <Item>(said: unknown, is: (one: unknown) => one is Item): said is Item[] =>
  Array.isArray(said) && (said as unknown[]).every(is)

const isText = (said: unknown): said is string => typeof said === 'string'

const areTexts = (said: object, ...keys: string[]) =>
  keys.every((key) => has(said, key) && isText(said[key]))

const among = (choices: readonly unknown[], value: unknown) => choices.includes(value)

/** An address becomes a link: nothing else than a page of a site. */
const isPage = (said: unknown) => isText(said) && said.startsWith('https://')

const isTerritory = (said: unknown): said is Territory =>
  has(said, 'jurisdiction') &&
  isText(said.jurisdiction) &&
  has(said, 'passages') &&
  isList(said.passages, isPassage) &&
  has(said, 'not_read') &&
  isList(said.not_read, isSource)

const isPassage = (said: unknown): said is Passage =>
  has(said, 'url') &&
  isPage(said.url) &&
  areTexts(said, 'grade', 'language', 'section', 'says') &&
  has(said, 'relation') &&
  among(RELATIONS, said.relation) &&
  has(said, 'label') &&
  among(LABELS, said.label) &&
  has(said, 'page') &&
  (said.page === null || typeof said.page === 'number') &&
  has(said, 'source') &&
  isSource(said.source) &&
  has(said.source, 'read_on') &&
  isText(said.source.read_on) &&
  !Number.isNaN(Date.parse(said.source.read_on))

const isSource = (said: unknown): said is Source =>
  has(said, 'url') &&
  isPage(said.url) &&
  areTexts(said, 'title', 'authority') &&
  has(said, 'kind') &&
  among(KINDS, said.kind) &&
  has(said, 'languages') &&
  isList(said.languages, isText)
