import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import {
  document as kept,
  drawing,
  folder,
  LEO,
  MIA,
  open,
  PROFILES,
  type Reply,
} from './pages-from-school'
import { field, line, reading, rewrite, text, wide } from './text-of-page'

const SEARCH = `POST ${LEO}/search`
const PDF = { kind: 'application/pdf', width: null, height: null }

beforeEach(() => {
  drawing()
  wide(720)
  // jsdom has no screen to move.
  Element.prototype.scrollIntoView = vi.fn()
})

const page = (document_id: string, at: number, ...lines: [number, string][]) => ({
  document_id,
  page: at,
  lines: lines.map(([number, words]) => ({ line: number, text: words })),
})
const answer = (found: object[] = [], over: object = {}) =>
  Response.json({ found, more: false, unread: 0, ...over })
const BOTH = [page('b', 2, [1, 'Une part de tarte.']), page('a', 0, [0, 'Deux parts.'])]

async function openFolder(replies: Record<string, Reply> = {}, locale: 'en' | 'fr' = 'en') {
  const opened = open(
    { [`GET ${LEO}`]: () => Response.json([kept('a'), kept('b', PDF), kept('c')]), ...replies },
    locale,
  )
  const name = locale === 'en' ? 'Find a page by its words' : 'Retrouver une page par ses mots'
  const asked = await screen.findByRole<HTMLInputElement>('searchbox', { name })
  const search = async (words: string) => {
    await userEvent.clear(asked)
    await userEvent.type(asked, `${words}{Enter}`)
  }
  return { ...opened, asked, search }
}

const says = (words: string | RegExp) =>
  vi.waitFor(() => expect(screen.getByRole('search')).toHaveTextContent(words))
const documents = () =>
  folder()
    .getAllByRole('button', { name: /^Download/ })
    .map((button) => button.closest('li') as HTMLElement)

test('keeps the documents that hold the words, the best first, with their lines', async () => {
  const { search, sent } = await openFolder({ [SEARCH]: () => answer(BOTH) })
  expect(documents()).toHaveLength(3)
  expect(screen.getByRole('search')).toHaveTextContent('All the words must be on the same page.')
  await search('une part')
  await says('Pages found: 2.')
  const shown = documents()
  expect(shown.map((one) => one.textContent)).toEqual([
    expect.stringMatching(/^PDF.*Une part de tarte\./),
    expect.stringMatching(/^Photo.*Deux parts\./),
  ])
  const [asked] = sent(SEARCH)
  expect(JSON.parse(String(asked?.options.body))).toEqual({ words: 'une part' })
  expect(asked?.options.headers).toEqual({ 'Content-Type': 'application/json' })
  expect(sent(`POST ${LEO}/search`).map(({ what }) => what)).toEqual([SEARCH])
  expect(
    within(shown[0] as HTMLElement).getByRole('button', { name: /^Open page 3/ }),
  ).toBeVisible()
})

test('shows several pages of one document together', async () => {
  const found = [page('b', 2, [0, 'un']), page('a', 0, [0, 'deux']), page('b', 0, [0, 'trois'])]
  const { search } = await openFolder({ [SEARCH]: () => answer(found) })
  await search('un')
  await says('Pages found: 3.')
  const [first, second, ...others] = documents()
  expect(others).toEqual([])
  expect(
    within(first as HTMLElement)
      .getAllByRole('button', { name: /^Open page/ })
      .map((button) => button.textContent),
  ).toEqual(['Open page 3', 'Open page 1'])
  expect(second).toHaveTextContent('deux')
})

test('goes back to every document, with the keyboard in the field', async () => {
  const { search, asked } = await openFolder({ [SEARCH]: () => answer(BOTH) })
  expect(screen.queryByRole('button', { name: 'Show every document' })).toBeNull()
  await search('part')
  await userEvent.click(await screen.findByRole('button', { name: 'Show every document' }))
  expect(documents()).toHaveLength(3)
  expect(asked).toHaveValue('')
  expect(asked).toHaveFocus()
  expect(screen.getByRole('search')).not.toHaveTextContent('Pages found')
  expect(screen.queryByRole('button', { name: /^Open page/ })).toBeNull()
})

test('opens the text at the page and at the line that was found', async () => {
  const pages = [[line('one')], [line('two')], [line('three'), line('Une part de tarte.')]]
  const { search } = await openFolder({
    [SEARCH]: () => answer(BOTH),
    [`GET ${LEO}/b/reading`]: () => Response.json(reading({ pages })),
  })
  await search('part')
  await userEvent.click(await screen.findByRole('button', { name: /^Open page 3/ }))
  expect(await field(2)).toHaveValue('Une part de tarte.')
  expect(text().getByText('Page 3 of 3')).toBeVisible()
  const [other, one] = text().getAllByRole('listitem')
  expect(one).toHaveFocus()
  expect(one).toHaveClass('found')
  expect(other).not.toHaveClass('found')
  const before = text().getByRole('button', { name: 'Page before' })
  await userEvent.click(before)
  expect(await field(1)).toHaveValue('two')
  await userEvent.click(text().getByRole('button', { name: 'Next page' }))
  expect(text().getByRole('button', { name: 'Page before' })).toBeVisible()
  expect(text().getAllByRole('listitem')[1]).not.toHaveFocus()
})

test('brings the line back when the strips have pushed it, unless the person went elsewhere', async () => {
  const sent: (() => void)[] = []
  const picture = () =>
    new Promise<Response>((resolve) =>
      sent.push(() => resolve(new Response('p', { headers: { 'content-type': 'image/jpeg' } }))),
    )
  const { search } = await openFolder({
    [SEARCH]: () => answer([page('a', 0, [1, 'two'])]),
    [`GET ${LEO}/a/reading`]: () => Response.json(reading({ pages: [[line('one'), line('two')]] })),
    [`GET ${LEO}/a/content`]: picture,
  })
  const moved = vi.mocked(Element.prototype.scrollIntoView)
  await search('two')
  for (const leaves of [false, true]) {
    await userEvent.click(await screen.findByRole('button', { name: /^Open page 1/ }))
    await vi.waitFor(() => expect(text().getAllByRole('listitem')[1]).toHaveFocus())
    if (leaves) (await field(1)).focus()
    moved.mockClear()
    await vi.waitFor(() => expect(sent).toHaveLength(1))
    sent.pop()?.()
    expect(await text().findByRole('img', { name: 'Line 2 on the page' })).toBeVisible()
    if (leaves) expect(moved).not.toHaveBeenCalled()
    else expect(moved.mock.contexts).toContain(text().getAllByRole('listitem')[1])
  }
})

test('goes to another found page of the text that is open, and to the same one again', async () => {
  const found = [page('b', 1, [0, 'two']), page('b', 0, [0, 'one'])]
  const { search } = await openFolder({
    [SEARCH]: () => answer(found),
    [`GET ${LEO}/b/reading`]: () =>
      Response.json(reading({ pages: [[line('one')], [line('two')]] })),
  })
  await search('o')
  const go = (number: number) =>
    userEvent.click(screen.getByRole('button', { name: new RegExp(`^Open page ${number}`) }))
  await screen.findByRole('button', { name: /^Open page 2/ })
  for (const [number, words] of [
    [2, 'two'],
    [1, 'one'],
    [1, 'one'],
  ] as const) {
    await go(number)
    await vi.waitFor(async () => expect(await field(1)).toHaveValue(words))
    await vi.waitFor(() => expect(text().getByRole('listitem')).toHaveFocus())
  }
})

test('warns before it leaves a line that is not kept', async () => {
  const { search } = await openFolder({
    [SEARCH]: () => answer(BOTH),
    [`GET ${LEO}/c/reading`]: () => Response.json(reading()),
    [`GET ${LEO}/b/reading`]: () => Response.json(reading({ pages: [[], [], [line('b')]] })),
  })
  const [, , last] = documents()
  await userEvent.click(within(last as HTMLElement).getByRole('button', { name: /^Text/ }))
  await rewrite(1, 'mine')
  await search('part')
  const go = async () =>
    userEvent.click(await screen.findByRole('button', { name: /^Open page 3/ }))
  await go()
  expect(await text().findByText(/^A line is not kept yet/)).toBeVisible()
  expect(await field(1)).toHaveValue('mine')
  await go()
  await vi.waitFor(async () => expect(await field(1)).toHaveValue('b'))
})

test('says that nothing holds the words, and what was not searched', async () => {
  const { search, asked } = await openFolder({ [SEARCH]: () => answer([], { unread: 2 }) })
  await search('tarte')
  await says('No page that was read holds all these words.')
  await says('Documents without a text, so not searched: 2.')
  expect(asked).toHaveValue('tarte')
  expect(folder().queryByRole('button', { name: /^Download/ })).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'Show every document' }))
  expect(documents()).toHaveLength(3)
})

test('says what was not searched beside what was found, and nothing when all was', async () => {
  let unread = 1
  const { search } = await openFolder({ [SEARCH]: () => answer(BOTH, { unread }) })
  await search('part')
  await says(/Pages found: 2\..*not searched: 1\./)
  unread = 0
  await search('part')
  await vi.waitFor(() => expect(screen.getByRole('search')).not.toHaveTextContent('not searched'))
})

test('says that there are more', async () => {
  const { search } = await openFolder({ [SEARCH]: () => answer(BOTH, { more: true }) })
  await search('part')
  await says('More than 2 pages found.')
})

test.each(['', '   ', '?!'])('asks nothing for "%s"', async (words) => {
  const { search, sent } = await openFolder()
  await search(words)
  await says('Write at least one letter or one number.')
  expect(sent(SEARCH)).toEqual([])
  expect(documents()).toHaveLength(3)
})

const refused = (status: number, code: string) => () => Response.json({ code }, { status })

test.each<[string, Reply, RegExp]>([
  ['there is no word for the server', refused(422, 'no_words'), /^.*Write at least one letter/],
  ['the session is over', refused(401, 'not_signed_in'), /cannot be made now/],
  ['the session is of a child', refused(403, 'adult_only'), /cannot be made now/],
  ['the server is down', refused(503, 'unavailable'), /no clear answer/],
  ['the network is cut', () => Promise.reject(new TypeError('net')), /no clear answer/],
  ['something else answers', () => Response.json({ found: [] }), /no clear answer/],
  ['a page is not one', () => answer([{ document_id: 'a', page: '0', lines: [] }]), /no clear/],
])('keeps the words and every document when %s', async (_case, reply, words) => {
  const { search, asked } = await openFolder({ [SEARCH]: reply })
  await search('part')
  await says(words)
  expect(asked).toHaveValue('part')
  expect(documents()).toHaveLength(3)
  expect(screen.getByRole('search')).not.toHaveTextContent('Pages found')
})

test('a failure does not leave the answer of another question', async () => {
  let reply: Reply = () => answer(BOTH)
  const { search } = await openFolder({ [SEARCH]: (options) => reply(options) })
  await search('part')
  await says('Pages found: 2.')
  reply = refused(503, 'unavailable')
  await search('tarte')
  await says(/no clear answer/)
  expect(documents()).toHaveLength(3)
})

test.each<[string, () => Response]>([
  ['an answer', () => answer(BOTH)],
  ['a failure', () => refused(503, 'unavailable')()],
])('only the last question counts, and %s that comes late changes nothing', async (_case, late) => {
  const waiting: ((answer: Response) => void)[] = []
  const { search } = await openFolder({
    [SEARCH]: () => new Promise((resolve) => waiting.push(resolve)),
  })
  await search('part')
  await says('Looking…')
  await search('tarte')
  await vi.waitFor(() => expect(waiting).toHaveLength(2))
  waiting[1]?.(answer([page('a', 0, [0, 'tarte'])]))
  await says('Pages found: 1.')
  waiting[0]?.(late())
  await new Promise((resolve) => setTimeout(resolve, 20))
  await says('Pages found: 1.')
  expect(documents()).toHaveLength(1)
})

test('nothing of one child stays for another', async () => {
  const { search } = await openFolder({
    [SEARCH]: () => answer(BOTH),
    [`GET ${MIA}`]: () => Response.json([kept('m')]),
  })
  await search('part')
  await says('Pages found: 2.')
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  await screen.findByRole('region', { name: 'Kept for Mia' })
  expect(await folder('Mia').findByRole('button', { name: /^Download/ })).toBeVisible()
  expect(screen.getByRole('searchbox')).toHaveValue('')
  expect(screen.getByRole('search')).not.toHaveTextContent('Pages found')
})

test('a page that is erased leaves the answer', async () => {
  const { search } = await openFolder({
    [SEARCH]: () => answer(BOTH),
    [`DELETE ${LEO}/b`]: () => new Response(null, { status: 204 }),
  })
  await search('part')
  await userEvent.click(await folder().findByRole('button', { name: /^Erase PDF/ }))
  await userEvent.click(folder().getByRole('button', { name: 'Yes, erase it' }))
  await says('Pages found: 1.')
  expect(documents()).toHaveLength(1)
})

test('reads the folder again when another adult added what is found', async () => {
  const pages = [kept('a')]
  const { search } = await openFolder({
    [`GET ${LEO}`]: () => Response.json(pages),
    [SEARCH]: () => answer(BOTH),
  })
  pages.push(kept('b', PDF))
  await search('part')
  await says('Pages found: 2.')
  expect(documents()).toHaveLength(2)
})

test.each<[string, Reply]>([
  ['empty', () => Response.json([])],
  ['out of reach', () => new Response('', { status: 502 })],
])('asks for no word when the folder is %s', async (_case, reply) => {
  open({
    [`GET ${LEO}`]: reply,
    [`GET ${PROFILES}`]: () => Response.json([{ id: LEO.split('/')[7], alias: 'Léo' }]),
  })
  await vi.waitFor(() => expect(folder().queryByText('Checking…')).toBeNull())
  expect(screen.queryByRole('search')).toBeNull()
})

test('speaks French', async () => {
  const { search } = await openFolder({ [SEARCH]: () => answer(BOTH, { unread: 1 }) }, 'fr')
  await search('part')
  await says(/Pages trouvées\s: 2\..*pas cherchés\s: 1\./)
  expect(screen.getByRole('button', { name: /^Ouvrir la page 3/ })).toBeVisible()
})
