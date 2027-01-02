import { cleanup, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { form, leo, mia, open, PROFILES } from './brief-page'

const LIST = `GET ${PROFILES.replace('/profiles', '/microphones')}`
const OF_LEO = `${PROFILES}/${leo.id}/microphone`
const last = (by_me: boolean) => ({ by_me, at: '2027-01-02T10:00:00Z' })
const one = (child: { id: string }, allows: string, who: object | null = null) => ({
  profile_id: child.id,
  allows,
  last: who,
})
const json =
  (body: unknown, status = 200) =>
  () =>
    Response.json(body, { status })
const closed = json([one(leo, 'nothing'), one(mia, 'nothing')])
const lines = async () =>
  (await (await form('Microphone')).findAllByRole('listitem')).map((line) => line.textContent)

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('it is closed for each child, and an adult opens it for one', async () => {
  const sent = open({
    [LIST]: [closed],
    [`PUT ${OF_LEO}`]: [
      json(one(leo, 'trying', last(true))),
      json(one(leo, 'nothing', last(true))),
    ],
  })
  expect(await lines()).toEqual([
    'LéoClosed.Let Léo try the microphoneLet Léo say their answers',
    'MiaClosed.Let Mia try the microphoneLet Mia say their answers',
  ])
  const place = await form('Microphone')
  expect(place.getByText(/The sound stays in that page/)).toBeVisible()
  await userEvent.click(place.getByRole('button', { name: 'Let Léo try the microphone' }))
  const close = await place.findByRole('button', { name: 'Close the microphone of Léo' })
  expect(close).toHaveFocus()
  expect((await lines())[0]).toMatch(/^LéoCan be tried\. Opened by you, January 2, 2027/)
  expect((await lines())[1]).toBe('MiaClosed.Let Mia try the microphoneLet Mia say their answers')
  await userEvent.click(close)
  await place.findByRole('button', { name: 'Let Léo try the microphone' })
  expect((await lines())[0]).toMatch(/^LéoClosed\. Closed by you, January 2, 2027/)
  expect(sent('PUT')).toEqual([
    [OF_LEO, { allows: 'trying' }],
    [OF_LEO, { allows: 'nothing' }],
  ])
})

test('another adult is never named', async () => {
  open({ [LIST]: [json([one(leo, 'trying', last(false)), one(mia, 'nothing', last(false))])] })
  const [first, second] = await lines()
  expect(first).toMatch(/Opened by another adult, /)
  expect(second).toMatch(/Closed by another adult, /)
})

test.each([
  ['the server is broken', json({}, 503)],
  ['the answer is strange', json([{ ...one(leo, 'perhaps') }])],
  ['one answer of two is strange', json([one(leo, 'nothing'), { ...one(mia, 'perhaps') }])],
  ['a date is strange', json([one(leo, 'trying', { by_me: true, at: 'soon' })])],
])('what is not known is never said to be closed: %s', async (_case, reply) => {
  open({ [LIST]: [reply] })
  const place = await form('Microphone')
  expect(await place.findByText(/We cannot tell now for whom the microphone is open/)).toBeVisible()
  expect(place.queryByRole('button')).toBeNull()
  expect(place.queryByText('Closed.')).toBeNull()
})

test('a child who is missing in the answer has no line that says closed', async () => {
  open({ [LIST]: [json([one(leo, 'nothing')])] })
  await waitFor(async () =>
    expect(await lines()).toEqual([
      'LéoClosed.Let Léo try the microphoneLet Léo say their answers',
    ]),
  )
  const place = await form('Microphone')
  expect(place.getByText(/We cannot tell now/)).toBeVisible()
})

test.each([
  ['lost', () => Promise.reject(new TypeError('network')), /There was no clear answer/],
  ['refused', json({ code: 'adult_only' }, 403), /This cannot be done now/],
  ['strange', json({ ok: true }), /There was no clear answer/],
])('after an answer that is %s, the page reads again what is true', async (_case, reply, why) => {
  open({
    [LIST]: [closed, json([one(leo, 'trying', last(true)), one(mia, 'nothing')])],
    [`PUT ${OF_LEO}`]: [reply],
  })
  const place = await form('Microphone')
  await userEvent.click(await place.findByRole('button', { name: 'Let Léo try the microphone' }))
  expect(await place.findByText(why)).toBeVisible()
  expect(place.getByRole('button', { name: 'Close the microphone of Léo' })).toBeVisible()
})

test('two touches are one wish', async () => {
  let answer = () => undefined as unknown
  const sent = open({
    [LIST]: [closed],
    [`PUT ${OF_LEO}`]: [
      () =>
        new Promise((done) => {
          answer = () => done(Response.json(one(leo, 'trying', last(true))))
        }),
    ],
  })
  const place = await form('Microphone')
  await userEvent.dblClick(await place.findByRole('button', { name: 'Let Léo try the microphone' }))
  expect(sent('PUT')).toHaveLength(1)
  answer()
  await place.findByRole('button', { name: 'Close the microphone of Léo' })
})

test('a child who was just added is asked for', async () => {
  const zoe = { id: '019b0000-0000-7000-8000-00000000000c', alias: 'Zoe' }
  const profiles = [leo]
  open(
    { [LIST]: [json([one(leo, 'nothing')]), json([one(leo, 'nothing'), one(zoe, 'nothing')])] },
    { profiles },
  )
  await screen.findByRole('button', { name: 'Let Léo try the microphone' })
  profiles.push(zoe)
  await userEvent.type(screen.getByLabelText('Nickname of the child'), 'Zoe{Enter}')
  expect(await screen.findByRole('button', { name: 'Let Zoe try the microphone' })).toBeVisible()
})

test('without a child, there is nothing to open', async () => {
  open({ [LIST]: [json([])] }, { profiles: [] })
  await screen.findByText(/Who is learning/)
  await screen.findByLabelText('Nickname of the child')
  expect(screen.queryByRole('region', { name: 'Microphone' })).toBeNull()
})

test('to say an answer is another question, and another button', async () => {
  const sent = open({
    [LIST]: [json([one(leo, 'trying', last(true)), one(mia, 'nothing')])],
    [`PUT ${OF_LEO}`]: [
      json(one(leo, 'answering', last(true))),
      json(one(leo, 'trying', last(true))),
      json(one(leo, 'nothing', last(true))),
    ],
  })
  const place = await form('Microphone')
  const names = () =>
    place.getAllByRole('button', { name: /Léo/ }).map((button) => button.textContent)
  const allow = await place.findByRole('button', { name: 'Let Léo say their answers' })
  expect(names()).toEqual(['Close the microphone of Léo', 'Let Léo say their answers'])
  expect(place.getByText(/the sound of the answer leaves the page/)).toBeVisible()
  expect(place.getByText(/nobody is warned/)).toBeVisible()
  await userEvent.click(allow)
  await waitFor(async () =>
    expect((await lines())[0]).toMatch(/^LéoCan say their answers\. Opened by you/),
  )
  expect(names()).toEqual(['Close the microphone of Léo', 'Only let Léo try the microphone'])
  await userEvent.click(place.getByRole('button', { name: 'Only let Léo try the microphone' }))
  await waitFor(async () => expect((await lines())[0]).toMatch(/^LéoCan be tried/))
  await userEvent.click(place.getByRole('button', { name: 'Close the microphone of Léo' }))
  await waitFor(async () => expect((await lines())[0]).toMatch(/^LéoClosed/))
  expect(sent('PUT').map(([, wish]) => wish)).toEqual([
    { allows: 'answering' },
    { allows: 'trying' },
    { allows: 'nothing' },
  ])
})
