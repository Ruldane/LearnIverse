import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'

import {
  chooseFiles,
  document as kept,
  drawing,
  file,
  folder,
  keep,
  LEO,
  mat,
  matSays,
  MIA,
  open,
  type Reply,
} from './pages-from-school'

beforeEach(() => {
  drawing()
})

const refuse =
  (status: number, code: string): Reply =>
  () =>
    Response.json({ code }, { status })

test.each<[string, Reply, RegExp]>([
  ['too_large', refuse(413, 'too_large'), /^This file is too large/],
  ['too_many_points', refuse(413, 'too_many_points'), /^This file is too large/],
  ['not_that_type', refuse(415, 'not_that_type'), /^This file is damaged/],
  ['unreadable', refuse(422, 'unreadable'), /^This file is damaged/],
  ['no_room', refuse(409, 'no_room'), /^The family has no room left/],
  ['unavailable', refuse(503, 'unavailable'), /^Another file is being received/],
  ['too_slow', refuse(408, 'too_slow'), /^There was no clear answer/],
  ['not_signed_in', refuse(401, 'not_signed_in'), /^This page cannot be kept now/],
  ['adult_only', refuse(403, 'adult_only'), /^This page cannot be kept now/],
  ['no_such_profile', refuse(404, 'no_such_profile'), /^This page cannot be kept now/],
  ['a proxy', () => new Response('<html>', { status: 502 }), /^There was no clear answer/],
  ['a strange yes', () => Response.json({ id: 'new' }), /^There was no clear answer/],
  ['a cut network', () => Promise.reject(new TypeError('net')), /^There was no clear answer/],
])('says what happened and keeps the page on the mat: %s', async (_case, reply, words) => {
  const { replies, sent } = open({ [`POST ${LEO}`]: reply })
  const page = file('jpeg')
  await userEvent.upload(await chooseFiles(), page)
  await userEvent.click(await keep())
  expect(await mat().findByText(words)).toBeVisible()
  expect(mat().getAllByRole('status')[0]).not.toHaveTextContent(/kept for/)
  replies[`POST ${LEO}`] = () => Response.json(kept('new'), { status: 201 })
  await userEvent.click(await keep())
  await matSays('It is kept for Léo.')
  expect(mat().queryByText(words)).toBeNull()
  expect(sent('POST')[1]?.options.body).toBe(page)
})

test('an answer that is lost reads the folder again, and the same page is not added twice', async () => {
  const { replies } = open({ [`POST ${LEO}`]: () => Promise.reject(new TypeError('net')) })
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  expect(await folder().findByText('Nothing yet.')).toBeVisible()
  replies[`GET ${LEO}`] = () => Response.json([kept('new')])
  await userEvent.click(await keep())
  expect(await folder().findByRole('listitem')).toBeVisible()
  replies[`POST ${LEO}`] = () => Response.json(kept('new'), { status: 201 })
  await userEvent.click(await keep())
  await matSays('It was already kept for Léo. Nothing was added.')
  expect(folder().getAllByRole('listitem')).toHaveLength(1)
})

test.each<[string, string, () => Response]>([
  ['comes after the page', 'late', () => Response.json([])],
  ['could not be read before', 'broken', () => new Response('', { status: 502 })],
])('a page that was just kept is shown although the folder %s', async (_case, when, first) => {
  let late: (response: Response) => void = () => undefined
  const { replies } = open({
    ...{ [`POST ${LEO}`]: () => Response.json(kept('new'), { status: 201 }) },
    [`GET ${LEO}`]: () => (when === 'late' ? new Promise((resolve) => (late = resolve)) : first()),
  })
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  await keep()
  replies[`GET ${LEO}`] = () => Response.json([kept('new'), kept('before')])
  await userEvent.click(await keep())
  await matSays('It is kept for Léo.')
  late(first())
  await vi.waitFor(() => expect(folder().getAllByRole('listitem')).toHaveLength(2))
  await new Promise((resolve) => setTimeout(resolve, 20))
  expect(folder().getAllByRole('listitem')).toHaveLength(2)
})

test('the name on the button is the child who receives it', async () => {
  const { sent } = open({ [`POST ${MIA}`]: () => Response.json(kept('new'), { status: 201 }) })
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  await userEvent.click(await keep('Mia'))
  await matSays('It is kept for Mia.')
  expect(sent('POST').map(({ what }) => what)).toEqual([`POST ${MIA}`])
  expect(folder('Mia').getAllByRole('listitem')).toHaveLength(1)
  await userEvent.click(screen.getByRole('radio', { name: 'Léo' }))
  expect(await folder().findByText('Nothing yet.')).toBeVisible()
  expect(mat().getByRole('status', { hidden: true })).not.toHaveTextContent(/kept for/)
})

test('while a page is prepared, the child stays the same, and nothing leaves after "Stop"', async () => {
  let ready: () => void = () => undefined
  drawing({ until: new Promise((resolve) => (ready = resolve)) })
  const { sent } = open({
    [`POST ${LEO}`]: () => Response.json(kept('new'), { status: 201 }),
  })
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  await userEvent.click(await screen.findByRole('button', { name: 'Turn' }))
  await userEvent.click(await keep())
  await matSays('The page is being prepared…')
  expect(screen.getByRole('radio', { name: 'Mia' })).toBeDisabled()
  await userEvent.click(screen.getByRole('button', { name: 'Stop' }))
  ready()
  await matSays(/^You stopped it/)
  expect(sent('POST')).toEqual([])
  await userEvent.click(await keep())
  await matSays('It is kept for Léo.')
  expect(sent('POST')).toHaveLength(1)
})

test('while a page leaves, the child stays the same, nothing leaves twice, and it can be stopped', async () => {
  let signal: AbortSignal | null | undefined
  const { sent } = open({
    [`POST ${LEO}`]: (options) =>
      new Promise((_yes, no) => {
        signal = options.signal
        signal?.addEventListener('abort', () => no(new DOMException('stopped', 'AbortError')))
      }),
  })
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  await userEvent.click(await keep())
  expect(await mat().findByText('The page is being sent…')).toBeVisible()
  expect(screen.getByRole('radio', { name: 'Mia' })).toBeDisabled()
  expect(screen.queryByRole('button', { name: /^Keep it/ })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Put it aside' })).toBeNull()
  await userEvent.click(screen.getByRole('button', { name: 'Stop' }))
  expect(signal?.aborted).toBe(true)
  await matSays(/^You stopped it/)
  expect(screen.getByRole('radio', { name: 'Mia' })).toBeEnabled()
  await vi.waitFor(() => expect(sent(`GET ${LEO}`)).toHaveLength(2))
  expect(sent('POST')).toHaveLength(1)
})
