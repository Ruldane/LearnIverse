import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'

import {
  ADDRESS,
  at,
  bring,
  came,
  given,
  gives,
  label,
  late,
  open,
  way,
  write,
} from './given-addresses'
import { document as kept, drawing, folder, LEO, MIA, WEB } from './pages-from-school'

beforeEach(() => {
  drawing()
})

const CAME = 'A page came from the web.'
const choose = (name: string) => userEvent.click(screen.getByRole('radio', { name }))
const opened = () => screen.findByRole('region', { name: 'Kept for Léo' })
const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

test('a page that came another day is not announced', async () => {
  open({ [`GET ${LEO}`]: gives([kept('a')]), [`GET ${LEO}/imports`]: gives([came('1', 'a')]) })
  await opened()
  expect(await folder().findByText(/^From the web/)).toBeVisible()
  expect(screen.queryByText(CAME)).toBeNull()
})

test('a page that comes at once is announced, for its child only, until the next address', async () => {
  const { replies } = open({ [`POST ${LEO}/imports`]: gives(given('1'), 202) })
  await write()
  replies[`GET ${LEO}/imports`] = gives([came('1', 'a')])
  replies[`GET ${LEO}`] = gives([kept('a')])
  await bring()
  expect(await folder().findByText(CAME)).toBeVisible()
  await choose('Mia')
  expect(await folder('Mia').findByText('Nothing yet.')).toBeVisible()
  expect(screen.queryByText(CAME)).toBeNull()
  await choose('Léo')
  expect(await folder().findByText(CAME)).toBeVisible()
  replies[`POST ${LEO}/imports`] = gives({ code: 'too_many_today' }, 409)
  await write()
  await bring()
  expect(await label().findByText(/^The family gave 50/)).toBeVisible()
  expect(screen.queryByText(CAME)).toBeNull()
})

test('the addresses of a child are neither shown nor asked for under another one', async () => {
  const { sent } = open({
    [`GET ${LEO}/imports`]: gives([given('1')]),
    [`GET ${MIA}/imports`]: () => new Promise(() => undefined),
  })
  await way()
  await choose('Mia')
  expect(await folder('Mia').findByText('Nothing yet.')).toBeVisible()
  expect(screen.queryByText('school.example')).toBeNull()
  const times = sent(`GET ${LEO}/imports`).length
  await pause(1_500)
  expect(sent(`GET ${LEO}/imports`)).toHaveLength(times)
})

test('what is known of a child does not hide that nothing is known of another one', async () => {
  open({ [`GET ${MIA}/imports`]: () => new Response('', { status: 502 }) })
  await opened()
  expect(await folder().findByText('Nothing yet.')).toBeVisible()
  await choose('Mia')
  expect(await folder('Mia').findByText(/^We cannot tell now which pages/)).toBeVisible()
})

test('what is written while an address leaves stays', async () => {
  let answer: (said: Response) => void = () => undefined
  open({ [`POST ${LEO}/imports`]: () => new Promise((resolve) => (answer = resolve)) })
  const field = await write()
  await bring()
  await userEvent.type(field, '?next')
  answer(Response.json(given('1'), { status: 202 }))
  expect(await label().findByText(/^It is on its way/)).toBeVisible()
  expect(field).toHaveValue(`${ADDRESS}?next`)
})

test('closed then opened again by another adult, the reason is said once', async () => {
  open({ [`POST ${LEO}/imports`]: gives({ code: 'web_closed' }, 409) })
  const field = await write()
  await bring()
  expect(await label().findAllByText(/^The door was closed meanwhile/)).toHaveLength(1)
  expect(field).toHaveValue(ADDRESS)
})

test('a reason goes when the next wish is heard', async () => {
  const { replies } = open({ [`PUT ${WEB}`]: () => new Response('', { status: 502 }) })
  await write()
  const close = screen.getByRole('button', { name: 'Close the door' })
  await userEvent.click(close)
  expect(await label().findByText(/^There was no clear answer/, undefined, late)).toBeVisible()
  replies[`PUT ${WEB}`] = gives({
    opens: 'closed',
    changes: [{ opens: 'closed', by_me: true, at }],
  })
  await userEvent.click(close)
  expect(await label().findByText(/^Closed by you/)).toBeVisible()
  expect(label().queryByText(/^There was no clear answer/)).toBeNull()
})
