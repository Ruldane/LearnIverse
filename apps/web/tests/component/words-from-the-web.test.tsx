import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import { failed, given, gives, open, way } from './given-addresses'
import { document as kept, drawing, folder, LEO, type Reply } from './pages-from-school'
import { wide } from './text-of-page'

beforeEach(() => {
  drawing()
  wide(600)
})

const PAGE = kept('a', { kind: 'text/plain', size: 4_000, width: null, height: null })
const line = (text: string) => ({
  text,
  left: 0,
  top: 0,
  width: 1,
  height: 1,
  how: 'written',
  score: null,
})
const READ = {
  id: 'r',
  asked_at: '2027-01-02T09:05:00Z',
  state: 'completed',
  failure: null,
  pages: [[line('The cake'), line('Three quarters are left.')], [line('The end')]],
  corrections: [],
}
const openFolder = async (replies: Record<string, Reply> = {}, locale: 'en' | 'fr' = 'en') => {
  const opened = open({ [`GET ${LEO}`]: gives([PAGE]), ...replies }, locale)
  await screen.findByRole('region', { name: locale === 'en' ? 'Kept for Léo' : 'Gardé pour Léo' })
  return opened
}

test('the words of a web page are a document that has nothing to look at', async () => {
  await openFolder()
  const [page] = await folder().findAllByRole('listitem')
  expect(page).toHaveTextContent(/^Words of a web page, January 1, 2027.*4 kB/)
  expect(folder().queryByRole('button', { name: /^See/ })).toBeNull()
  expect(folder().getByRole('button', { name: /^Text Words of a web page/ })).toBeVisible()
})

test('they are read in lines, without asking for a picture that cannot be', async () => {
  const { sent } = await openFolder({ [`GET ${LEO}/a/reading`]: gives(READ) })
  await userEvent.click(await folder().findByRole('button', { name: /^Text/ }))
  const text = within(screen.getByRole('region', { name: 'The text of this page' }))
  expect(await text.findByDisplayValue('Three quarters are left.')).toBeVisible()
  expect(text.getByText(/^These are the words of a web page, without its pictures/)).toBeVisible()
  expect(text.queryByText(/There is no picture of this page/)).toBeNull()
  expect(text.queryByText(/cannot be opened/)).toBeNull()
  await userEvent.click(text.getByRole('button', { name: 'Next page' }))
  expect(await text.findByDisplayValue('The end')).toBeVisible()
  expect(sent(`GET ${LEO}/a/content`)).toEqual([])
  expect(sent(`GET ${LEO}/a/reading/`)).toEqual([])
})

test.each<[string, string, boolean]>([
  ['text', 'text/plain; charset=utf-8', true],
  ['a page that a browser runs', 'text/html; charset=utf-8', false],
])('what is downloaded is %s', async (_case, type, saves) => {
  const saved = vi.fn()
  URL.createObjectURL = vi.fn(() => 'blob:kept')
  URL.revokeObjectURL = vi.fn()
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    saved(this.download)
  })
  await openFolder({
    [`GET ${LEO}/a/content`]: () => new Response('words', { headers: { 'content-type': type } }),
  })
  await userEvent.click(await folder().findByRole('button', { name: /^Download/ }))
  if (saves) await vi.waitFor(() => expect(saved).toHaveBeenCalledWith('learniverse-a.txt'))
  else {
    expect(await folder().findByText(/^This page cannot be opened now/)).toBeVisible()
    expect(saved).not.toHaveBeenCalled()
  }
})

test('a page without words says what to do, and is not asked for again', async () => {
  await openFolder({ [`GET ${LEO}/imports`]: gives([failed('1', 'no_text')]) })
  expect(await (await way()).findByText(/^No text was found in this page/)).toHaveTextContent(
    'Open it in your browser, print it to a PDF, then put it on the mat.',
  )
  expect((await way()).queryByRole('button', { name: /^Try again/ })).toBeNull()
})

test('an address that was refused when web pages could not come is given again', async () => {
  const { replies, sent } = await openFolder({
    [`GET ${LEO}/imports`]: gives([failed('1', 'web_page')]),
    [`POST ${LEO}/imports`]: gives(given('2'), 202),
    [`DELETE ${LEO}/imports/1`]: () => new Response(null, { status: 204 }),
  })
  expect(await (await way()).findByText(/They can now/)).toBeVisible()
  replies[`GET ${LEO}/imports`] = gives([given('2')])
  await userEvent.click((await way()).getByRole('button', { name: /^Try again/ }))
  expect(await (await way()).findByText('It waits for its turn.')).toBeVisible()
  expect(sent(`POST ${LEO}/imports`)).toHaveLength(1)
})

test('all of it is said in French', async () => {
  await openFolder(
    {
      [`GET ${LEO}/a/reading`]: gives(READ),
      [`GET ${LEO}/imports`]: gives([failed('1', 'no_text')]),
    },
    'fr',
  )
  expect(await screen.findByLabelText('Adresse d’une page, d’un PDF ou d’une image')).toBeVisible()
  expect(await screen.findByText(/^Aucun texte n’a été trouvé/)).toBeVisible()
  await userEvent.click(await screen.findByRole('button', { name: /^Texte Mots d’une page web/ }))
  expect(await screen.findByText(/^Voici les mots d’une page web, sans ses images/)).toBeVisible()
})
