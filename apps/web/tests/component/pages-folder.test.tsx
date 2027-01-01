import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import {
  adult,
  document as kept,
  drawing,
  folder,
  LEO,
  MIA,
  open,
  PROFILES,
  type Reply,
} from './pages-from-school'

beforeEach(() => {
  drawing()
})

const content = (type = 'image/jpeg') =>
  new Response('bytes', { headers: { 'content-type': type } })
const findFolder = async (name = 'Léo') => {
  await screen.findByRole('region', { name: `Kept for ${name}` })
  return folder(name)
}

test('says what is kept, and shows a picture when it is asked', async () => {
  const pdf = kept('b', { kind: 'application/pdf', size: 300, width: null, height: null })
  const { sent } = open({
    [`GET ${LEO}`]: () => Response.json([kept('a'), pdf]),
    [`GET ${LEO}/a/content`]: () => content(),
  })
  const pages = await findFolder()
  const [photo, file] = await pages.findAllByRole('listitem')
  expect(photo).toHaveTextContent(/^Photo, January 1, 2027.*2.4 MB/)
  expect(file).toHaveTextContent(/^PDF, January 1, 2027.*1 kB/)
  expect(sent(`GET ${LEO}/`)).toEqual([])
  expect(pages.getAllByRole('button', { name: /^See/ })).toHaveLength(1)
  await userEvent.click(pages.getByRole('button', { name: /^See Photo/ }))
  expect(await pages.findByRole('img', { name: 'The kept page' })).toBeVisible()
  await userEvent.click(pages.getByRole('button', { name: /^Hide Photo/ }))
  expect(pages.queryByRole('img')).toBeNull()
})

test('downloads under a name that says nothing of the child', async () => {
  const saved = vi.fn()
  URL.createObjectURL = vi.fn(() => 'blob:kept')
  URL.revokeObjectURL = vi.fn()
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    saved(this.href, this.download)
  })
  open({
    [`GET ${LEO}`]: () => Response.json([kept('a')]),
    [`GET ${LEO}/a/content`]: () => content(),
  })
  const pages = await findFolder()
  await userEvent.click(await pages.findByRole('button', { name: /^Download/ }))
  await vi.waitFor(() =>
    expect(saved).toHaveBeenCalledExactlyOnceWith('blob:kept', 'learniverse-a.jpg'),
  )
})

test.each<[string, Reply]>([
  ['it was erased somewhere else', () => new Response('{}', { status: 404 })],
  ['another thing answers', () => content('text/html')],
  ['the network is cut', () => Promise.reject(new TypeError('net'))],
])('says that a page cannot be opened when %s', async (_case, reply) => {
  open({ [`GET ${LEO}`]: () => Response.json([kept('a')]), [`GET ${LEO}/a/content`]: reply })
  const pages = await findFolder()
  await userEvent.click(await pages.findByRole('button', { name: /^See/ }))
  expect(await pages.findByText(/^This page cannot be opened now/)).toBeVisible()
  expect(pages.queryByRole('img')).toBeNull()
})

test('erases after a second question only', async () => {
  const { sent } = open({
    [`GET ${LEO}`]: () => Response.json([kept('a'), kept('b')]),
    [`DELETE ${LEO}/a`]: () => new Response(null, { status: 204 }),
  })
  const pages = await findFolder()
  const erase = async () =>
    userEvent.click((await pages.findAllByRole('button', { name: /^Erase/ }))[0] as HTMLElement)
  await erase()
  expect(pages.getByText(/^Erase it for good/)).toBeVisible()
  expect(pages.getByRole('button', { name: 'No, keep it' })).toHaveFocus()
  await userEvent.click(pages.getByRole('button', { name: 'No, keep it' }))
  expect(sent('DELETE')).toEqual([])
  await erase()
  await userEvent.click(pages.getByRole('button', { name: 'Yes, erase it' }))
  expect(await pages.findByText('It is erased.')).toBeVisible()
  expect(pages.getAllByRole('listitem')).toHaveLength(1)
  expect(sent('DELETE').map(({ what }) => what)).toEqual([`DELETE ${LEO}/a`])
  expect(screen.getByRole('region', { name: 'Kept for Léo' })).toHaveFocus()
})

test('does not say "erased" without a clear answer, and reads the folder again', async () => {
  const { sent } = open({
    [`GET ${LEO}`]: () => Response.json([kept('a')]),
    [`DELETE ${LEO}/a`]: () => new Response('', { status: 502 }),
  })
  const pages = await findFolder()
  await userEvent.click(await pages.findByRole('button', { name: /^Erase/ }))
  await userEvent.click(pages.getByRole('button', { name: 'Yes, erase it' }))
  expect(await pages.findByText(/Here is what is kept now/)).toBeVisible()
  expect(pages.queryByText('It is erased.')).toBeNull()
  expect(pages.getAllByRole('listitem')).toHaveLength(1)
  expect(sent(`GET ${LEO}`)).toHaveLength(2)
})

test('keeps what was known when nothing better comes', async () => {
  const { replies, sent } = open({ [`GET ${LEO}`]: () => Response.json([kept('a')]) })
  const pages = await findFolder()
  await userEvent.click(await pages.findByRole('button', { name: /^Erase/ }))
  replies[`GET ${LEO}`] = () => new Response('', { status: 502 })
  await userEvent.click(pages.getByRole('button', { name: 'Yes, erase it' }))
  expect(await pages.findByText(/Here is what is kept now/)).toBeVisible()
  expect(sent(`GET ${LEO}`)).toHaveLength(2)
  expect(pages.getAllByRole('listitem')).toHaveLength(1)
})

test('the pages of one child are not shown while those of another are asked for', async () => {
  open({
    [`GET ${LEO}`]: () => Response.json([kept('a')]),
    [`GET ${MIA}`]: () => new Promise(() => undefined),
  })
  expect(await (await findFolder()).findByRole('listitem')).toBeVisible()
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  expect(folder('Mia').getByText('Checking…')).toBeVisible()
  expect(folder('Mia').queryByRole('listitem')).toBeNull()
})

test('a folder that comes late is never shown for another child', async () => {
  let late: (response: Response) => void = () => undefined
  open({
    [`GET ${LEO}`]: () => new Promise((resolve) => (late = resolve)),
    [`GET ${MIA}`]: () => Response.json([]),
  })
  expect(await (await findFolder()).findByText('Checking…')).toBeVisible()
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  expect(await folder('Mia').findByText('Nothing yet.')).toBeVisible()
  late(Response.json([kept('a')]))
  await new Promise((resolve) => setTimeout(resolve, 20))
  expect(folder('Mia').queryByRole('listitem')).toBeNull()
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the answer has another shape', () => Response.json({ documents: [] })],
  ['a type is unknown', () => Response.json([kept('a', { kind: 'text/html' })])],
  ['a date is missing', () => Response.json([kept('a', { added_at: null })])],
  ['a date is not one', () => Response.json([kept('a', { added_at: 'soon' })])],
])('does not say "nothing yet" when %s', async (_case, reply) => {
  open({ [`GET ${LEO}`]: reply })
  const pages = await findFolder()
  expect(await pages.findByText('These pages cannot be shown.')).toBeVisible()
  expect(pages.queryByText('Nothing yet.')).toBeNull()
})

test.each<[string, Record<string, Reply>, string]>([
  [
    'somebody signed out',
    { 'GET /api/v1/auth/session': () => Response.json({ signed_in: false }) },
    'Sign in first.',
  ],
  [
    'a child',
    {
      'GET /api/v1/me': () =>
        Response.json({ ...adult, acting_as: 'learner', profile: { id: 'a', alias: 'Léo' } }),
    },
    'This is for an adult.',
  ],
  [
    'an adult without a space',
    { 'GET /api/v1/me': () => Response.json({ ...adult, workspaces: [] }) },
    'Add a child first.',
  ],
  [
    'an adult without a child',
    { [`GET ${PROFILES}`]: () => Response.json([]) },
    'Add a child first.',
  ],
  [
    'a server that is down',
    { 'GET /api/v1/auth/session': () => new Response('', { status: 502 }) },
    'These pages cannot be shown.',
  ],
  [
    'children out of reach',
    { [`GET ${PROFILES}`]: () => new Response('', { status: 502 }) },
    'These pages cannot be shown.',
  ],
])('offers nothing to %s', async (_case, replies, words) => {
  const { sent } = open(replies)
  expect(await screen.findByText(words)).toBeVisible()
  expect(screen.queryByLabelText('Choose files')).toBeNull()
  expect(screen.queryByRole('button')).toBeNull()
  expect(sent('').filter(({ what }) => what.includes('/documents'))).toEqual([])
  expect(screen.getByRole('link', { name: 'Back to my sheet' })).toBeVisible()
})

test('writes the same page in French', async () => {
  open({ [`GET ${LEO}`]: () => Response.json([kept('a')]) }, 'fr')
  const pages = await screen.findByRole('region', { name: 'Gardé pour Léo' })
  expect(await screen.findByText(/2,4\sMo/)).toBeVisible()
  expect(pages).toHaveTextContent(/Photo, 1 janvier 2027/)
  expect(screen.getByLabelText('Choisir des fichiers')).toBeInTheDocument()
})
