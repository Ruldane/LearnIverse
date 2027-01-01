import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import { drawing, LEO, type Reply } from './pages-from-school'
import { answer, BOTH, documents, openFolder, page, says, SEARCH } from './search-of-pages'
import { field, line, reading, text, wide } from './text-of-page'

const CLOSE = page('c', 0, [3, 'Il faut couper une tarte'], [4, 'en six parts.'])

beforeEach(() => {
  drawing()
  wide(720)
  // jsdom has no screen to move.
  Element.prototype.scrollIntoView = vi.fn()
})

test('shows what is close by its meaning after what holds the words, and says so', async () => {
  const { search } = await openFolder({ [SEARCH]: () => answer(BOTH, { perhaps: [CLOSE] }) })
  await search('part')
  await says(/Pages found: 2\..*perhaps speak of the same thing: 1\./)
  const shown = documents()
  expect(shown).toHaveLength(3)
  const [first, , last] = shown
  expect(first).not.toHaveTextContent('Perhaps')
  expect(last).toHaveTextContent(
    /Perhaps, by its meaning.*Il faut couper une tarte.*en six parts\./,
  )
  expect(screen.getAllByText('Perhaps, by its meaning')).toHaveLength(1)
})

test('never says that a page was found when nothing holds the words', async () => {
  const { search } = await openFolder({ [SEARCH]: () => answer([], { perhaps: [CLOSE] }) })
  await search('partager un gateau')
  await says(/No page that was read holds all these words\..*perhaps speak of the same thing: 1\./)
  expect(screen.getByRole('search')).not.toHaveTextContent('Pages found')
  expect(documents()).toHaveLength(1)
})

test('keeps both kinds of pages under one document, each with its own button', async () => {
  const found = [page('a', 0, [0, 'Deux parts.'])]
  const close = [page('a', 2, [1, 'Une tarte.']), page('b', 1, [0, 'Un gateau.'])]
  const pages = [[line('Deux parts.')], [], [line('Titre'), line('Une tarte.')]]
  const { search } = await openFolder({
    [SEARCH]: () => answer(found, { perhaps: close }),
    [`GET ${LEO}/a/reading`]: () => Response.json(reading({ pages })),
  })
  await search('part')
  await says('Pages found: 1.')
  const [first, second, ...others] = documents()
  expect(others).toEqual([])
  expect(second).toHaveTextContent('Un gateau.')
  const [words, meaning] = within(within(first as HTMLElement).getByRole('list')).getAllByRole(
    'listitem',
  )
  expect(words).toHaveTextContent('Deux parts.')
  expect(words).not.toHaveTextContent('Perhaps')
  expect(meaning).toHaveTextContent('Perhaps, by its meaning')
  await userEvent.click(
    within(meaning as HTMLElement).getByRole('button', { name: /^Open page 3 Perhaps/ }),
  )
  expect(await field(2)).toHaveValue('Une tarte.')
  expect(text().getAllByRole('listitem')[1]).toHaveFocus()
})

test('says when only the words were searched', async () => {
  const { search } = await openFolder({ [SEARCH]: () => answer(BOTH, { by_meaning: false }) })
  await search('part')
  await says(/Pages found: 2\..*Only the words were searched/)
})

test('says how many pages are still waiting, and nothing when none is', async () => {
  let not_yet = 4
  const { search } = await openFolder({ [SEARCH]: () => answer(BOTH, { not_yet }) })
  await search('part')
  await says(/meaning is not read yet: 4\./)
  not_yet = 0
  await search('part')
  await vi.waitFor(() => expect(screen.getByRole('search')).not.toHaveTextContent('not read yet'))
  expect(screen.getByRole('search')).not.toHaveTextContent('Only the words')
  expect(screen.getByRole('search')).not.toHaveTextContent(/same thing: \d/)
})

test('a page that is erased is not counted any more', async () => {
  const { search } = await openFolder({
    [SEARCH]: () => answer(BOTH, { perhaps: [CLOSE] }),
    [`DELETE ${LEO}/c`]: () => new Response(null, { status: 204 }),
  })
  await search('part')
  await says('same thing: 1.')
  const last = documents()[2] as HTMLElement
  await userEvent.click(within(last).getByRole('button', { name: /^Erase/ }))
  await userEvent.click(within(last).getByRole('button', { name: 'Yes, erase it' }))
  await vi.waitFor(() => expect(documents()).toHaveLength(2))
  expect(screen.getByRole('search')).not.toHaveTextContent(/same thing: \d/)
})

test('reads the folder again when what is close was added by another adult', async () => {
  const { search, sent } = await openFolder({
    [SEARCH]: () => answer([], { perhaps: [page('new', 0, [0, 'Une tarte.'])] }),
  })
  const before = sent(`GET ${LEO}`).length
  await search('part')
  await vi.waitFor(() => expect(sent(`GET ${LEO}`)).toHaveLength(before + 1))
})

test.each<[string, Reply]>([
  ['the close pages are missing', () => answer([], { perhaps: undefined })],
  ['a close page is not one', () => answer([], { perhaps: [{ page: 1 }] })],
  ['it does not say how it searched', () => answer([], { by_meaning: 'yes' })],
  ['it does not count what waits', () => answer([], { not_yet: null })],
])('believes nothing when %s', async (_case, reply) => {
  const { search } = await openFolder({ [SEARCH]: reply })
  await search('part')
  await says(/no clear answer/)
  expect(documents()).toHaveLength(3)
})

test('speaks French', async () => {
  const told = () => answer([], { perhaps: [CLOSE], not_yet: 2 })
  const { search } = await openFolder({ [SEARCH]: told }, 'fr')
  await search('part')
  await says(/peut-être de la même chose\s: 1\..*pas encore lu\s: 2\./)
  expect(screen.getByText('Peut-être, par le sens')).toBeVisible()
})
