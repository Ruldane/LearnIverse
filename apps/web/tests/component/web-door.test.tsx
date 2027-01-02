import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'

import { chooseFiles, drawing, file, LEO, open, WEB, type Reply } from './pages-from-school'

beforeEach(() => {
  drawing()
})

const at = '2027-01-02T09:05:00Z'
const stands = (opens: string, by_me = true) => ({ opens, changes: [{ opens, by_me, at }] })
const gives =
  (body: unknown): Reply =>
  () =>
    Response.json(body)
const label = async (name = 'From the web') => within(await screen.findByRole('region', { name }))
const button = (name: string) => screen.getByRole('button', { name })

test('a family that never chose is closed: no field, and what opening allows', async () => {
  open()
  const web = await label()
  expect(await web.findByText('The door to the web is closed. No address leaves.')).toBeVisible()
  expect(web.getByText(/no search, and nothing for a child/)).toBeVisible()
  expect(web.queryByText(/^Closed by/)).toBeNull()
  expect(screen.queryByLabelText(/^Address/)).toBeNull()
  expect(web.getAllByRole('button')).toHaveLength(1)
})

test('an adult opens it, writes an address at once, then closes it', async () => {
  const { sent } = open({
    [`PUT ${WEB}`]: ({ body }) => Response.json(stands(JSON.parse(String(body)).opens)),
  })
  const web = await label()
  await userEvent.click(await web.findByRole('button', { name: 'Open the door' }))
  expect(await web.findByText('The door to the web is open.')).toBeVisible()
  expect(web.getByText(/^Opened by you, January 2, 2027/)).toBeVisible()
  expect(web.getByLabelText(/^Address/)).toHaveFocus()
  expect(
    web.getByText(/^The site learns this address, the Internet address of your home/),
  ).toBeVisible()
  await userEvent.click(button('Close the door'))
  expect(await web.findByText(/^The door to the web is closed/)).toBeVisible()
  expect(web.getByText(/^Closed by you, January 2/)).toBeVisible()
  expect(button('Open the door')).toHaveFocus()
  expect(sent(`PUT ${WEB}`).map(({ options }) => options.body)).toEqual([
    '{"opens":"given"}',
    '{"opens":"closed"}',
  ])
})

test('says when another adult opened it, without a name', async () => {
  open({ [`GET ${WEB}`]: gives(stands('given', false)) })
  expect(await (await label()).findByText(/^Opened by another adult, January 2/)).toBeVisible()
  expect(screen.getByLabelText(/^Address/)).not.toHaveFocus()
})

test('a button pressed twice asks once', async () => {
  const { sent } = open({ [`PUT ${WEB}`]: () => new Promise(() => undefined) })
  const door = await (await label()).findByRole('button', { name: 'Open the door' })
  await userEvent.dblClick(door)
  expect(sent(`PUT ${WEB}`)).toHaveLength(1)
  expect(door).toBeDisabled()
})

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['the network is cut', () => Promise.reject(new TypeError('net'))],
  ['the state is unknown', gives({ opens: 'searched', changes: [] })],
  ['the past is missing', gives({ opens: 'closed' })],
  [
    'a day is not one',
    gives({ opens: 'given', changes: [{ opens: 'given', by_me: true, at: 'x' }] }),
  ],
  ['nobody knows who', gives({ opens: 'given', changes: [{ opens: 'given', at }] })],
  [
    'the past says something else',
    gives({ opens: 'closed', changes: [{ opens: 'given', by_me: true, at }] }),
  ],
  ['it is open and nobody opened it', gives({ opens: 'given', changes: [] })],
])('does not say that it is closed when %s', async (_case, reply) => {
  open({ [`GET ${WEB}`]: reply })
  const web = await label()
  expect(await web.findByText(/^We cannot tell now/)).toBeVisible()
  expect(screen.queryByText(/is closed|No address leaves/)).toBeNull()
  expect(web.queryByRole('button')).toBeNull()
  expect(screen.queryByLabelText(/^Address/)).toBeNull()
})

test('an answer that is lost promises nothing, and the door is read again', async () => {
  const { replies, sent } = open({ [`PUT ${WEB}`]: () => new Response('', { status: 502 }) })
  const web = await label()
  const door = await web.findByRole('button', { name: 'Open the door' })
  replies[`GET ${WEB}`] = gives(stands('given'))
  await userEvent.click(door)
  expect(await web.findByText(/^There was no clear answer/)).toBeVisible()
  expect(web.getByText('The door to the web is open.')).toBeVisible()
  expect(sent(`GET ${WEB}`)).toHaveLength(2)
})

test('a person who may not choose any more reads it', async () => {
  open({ [`PUT ${WEB}`]: () => Response.json({ code: 'adult_only' }, { status: 403 }) })
  const web = await label()
  await userEvent.click(await web.findByRole('button', { name: 'Open the door' }))
  expect(await web.findByText(/^This cannot be done now/)).toBeVisible()
  expect(web.getByText(/^The door to the web is closed/)).toBeVisible()
})

test('it leaves the mat to a page, and what was written comes back after it', async () => {
  open({ [`GET ${WEB}`]: gives(stands('given')), [`GET ${LEO}`]: gives([]) })
  const field = await screen.findByLabelText(/^Address/)
  await userEvent.type(field, 'https://school.example/')
  await userEvent.upload(await chooseFiles(), file('jpeg'))
  expect(await screen.findByRole('button', { name: 'Put it aside' })).toBeVisible()
  expect(field).not.toBeVisible()
  await userEvent.click(button('Put it aside'))
  expect(await screen.findByLabelText(/^Address/)).toHaveValue('https://school.example/')
  expect(field).toBeVisible()
})

test('writes the same in French', async () => {
  open({ [`GET ${WEB}`]: gives(stands('given')) }, 'fr')
  const web = await label('Depuis le web')
  expect(await web.findByText('La porte vers le web est ouverte.')).toBeVisible()
  expect(web.getByText(/^Ouverte par vous, 2 janvier 2027/)).toBeVisible()
  expect(web.getByRole('button', { name: 'Faire venir pour Léo' })).toBeVisible()
})
