import { fireEvent } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { challenge, form, LEO, open, pick, repair, said } from './brief-page'

const PUT = `PUT ${LEO}/mathematics`
const GET = `GET ${LEO}`
const { pace, first_help, minutes, version } = challenge
const same = { pace, first_help, minutes, until: null, paused: false }
const waits = { ...challenge, version: 'v2', paused: true, counts: false }
const WITHOUT = 'A lesson starts as if nothing was written.'

test('says until which day it is used', async () => {
  const until = '2999-01-12'
  const asked = open({
    [GET]: [() => said(challenge)],
    [PUT]: [() => Response.json({ ...challenge, until })],
  })
  const brief = await form()
  await brief.findByText('Written down.')
  const day = brief.getByLabelText('Last day, if there is one')
  expect(day).toHaveValue('')
  fireEvent.change(day, { target: { value: until } })
  expect(brief.getByText('Not written down yet.')).toBeVisible()
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(await brief.findByText('Written down. Used until January 12, 2999.')).toBeVisible()
  expect(day).toHaveValue(until)
  expect(asked('PUT')).toEqual([[`${LEO}/mathematics`, { after: version, ...same, until }]])
  fireEvent.change(day, { target: { value: '' } })
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(asked('PUT')[1]).toEqual([`${LEO}/mathematics`, { after: version, ...same }])
})

test('refuses a last day that is over', async () => {
  const asked = open({ [GET]: [() => said(challenge)] })
  const brief = await form()
  await brief.findByText('Written down.')
  const day = brief.getByLabelText('Last day, if there is one')
  fireEvent.change(day, { target: { value: '2020-01-12' } })
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(day).toBeInvalid()
  expect(asked('PUT')).toEqual([])
})

test('says when the last day is over, and what happens then', async () => {
  open({ [GET]: [() => said({ ...challenge, until: '2020-01-12', counts: false })] })
  const brief = await form()
  expect(await brief.findByText(`The last day was January 12, 2020. ${WITHOUT}`)).toBeVisible()
  expect(brief.queryByRole('button', { name: 'Pause' })).toBeNull()
})

test('pauses what is written, and keeps what is being chosen', async () => {
  const asked = open({
    [GET]: [() => said(challenge)],
    [PUT]: [() => Response.json(waits), () => Response.json(challenge)],
  })
  const brief = await form()
  await userEvent.click(await brief.findByRole('button', { name: 'Pause' }))
  expect(await brief.findByText(`On pause. ${WITHOUT}`)).toBeVisible()
  expect(brief.getByRole('button', { name: 'Use again' })).toHaveFocus()
  await pick(brief, 'Time for a session', '30 minutes')
  await userEvent.click(brief.getByRole('button', { name: 'Use again' }))
  expect(await brief.findByRole('button', { name: 'Pause' })).toBeVisible()
  expect(brief.getByText('Not written down yet.')).toBeVisible()
  expect(brief.getByRole('combobox', { name: 'Time for a session' })).toHaveDisplayValue(
    '30 minutes',
  )
  expect(asked('PUT').map(([, sent]) => sent)).toEqual([
    { after: version, ...same, paused: true },
    { after: 'v2', ...same },
  ])
})

test('a change written during a pause leaves it on pause', async () => {
  const asked = open({ [GET]: [() => said(waits)], [PUT]: [() => Response.json(waits)] })
  const brief = await form()
  await brief.findByText(`On pause. ${WITHOUT}`)
  await pick(brief, 'Time for a session', '30 minutes')
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(asked('PUT')[0]?.[1]).toEqual({ after: 'v2', ...same, minutes: 30, paused: true })
})

test('puts back what was written before', async () => {
  const old = { pace, first_help, minutes, replaced_on: '2027-01-12' }
  const asked = open(
    {
      [GET]: [() => said({ ...repair, paused: true, counts: false, before: [old] })],
      [PUT]: [() => Response.json(challenge)],
    },
    { locale: 'fr' },
  )
  const brief = await form('Comment commencer une leçon\u00a0?')
  const before = await brief.findByRole('list', { name: 'Ce qui était noté avant' })
  expect(before).toHaveTextContent('Un défi, Une question, 15 minutes')
  expect(before).toHaveTextContent('Remplacé le 12 janvier 2027')
  await pick(brief, 'Durée d’une séance', '30 minutes')
  const back = { name: 'Remettre Un défi, Une question, 15 minutes' }
  await userEvent.click(brief.getByRole('button', back))
  expect(await brief.findByText('C’est noté.')).toBeVisible()
  expect(brief.getByRole('combobox', { name: 'Durée d’une séance' })).toHaveDisplayValue(
    '15 minutes',
  )
  expect(brief.queryByRole('list')).toBeNull()
  expect(brief.getByRole('button', { name: 'Noter' })).toHaveFocus()
  expect(asked('PUT')).toEqual([[`${LEO}/mathematics`, { after: repair.version, ...same }]])
})

test.each([
  ['a day', { until: 'soon' }],
  ['a pause', { paused: 'no' }],
  ['a state', { counts: 'yes' }],
  ['a past', { before: [{ ...challenge, pace: 'other', replaced_on: '2027-01-12' }] }],
])('never guesses %s that it cannot read', async (_, wrong) => {
  open({ [GET]: [() => said({ ...challenge, ...wrong })] })
  expect(await (await form()).findByText('Impossible to say.')).toBeVisible()
})

test.each(['Put back A challenge, A question, 15 minutes', 'Write it down'])(
  'keeps a day chosen while the server answers to "%s"',
  async (name) => {
    const old = { pace, first_help, minutes, replaced_on: '2027-01-12' }
    let answer = () => {}
    const asked = open({
      [GET]: [() => said({ ...repair, before: [old] })],
      [PUT]: [
        () =>
          new Promise<Response>((resolve) => {
            answer = () => resolve(Response.json(challenge))
          }),
      ],
    })
    const brief = await form()
    await brief.findByText('Written down.')
    await pick(brief, 'Time for a session', '30 minutes')
    await userEvent.click(brief.getByRole('button', { name }))
    expect(brief.getByText('Writing it down…')).toBeVisible()
    const save = brief.getByRole('button', { name: 'Write it down' })
    expect(save).toHaveAttribute('aria-disabled', 'true')
    await userEvent.click(save)
    expect(asked('PUT')).toHaveLength(1)
    const day = brief.getByLabelText('Last day, if there is one')
    day.focus()
    fireEvent.change(day, { target: { value: '2999-01-12' } })
    answer()
    expect(await brief.findByText('Not written down yet.')).toBeVisible()
    expect(save).not.toHaveAttribute('aria-disabled', 'true')
    expect(day).toHaveValue('2999-01-12')
    expect(day).toHaveFocus()
    // What was sent is settled: only what came later is still to write.
    const length = brief.getByRole('combobox', { name: 'Time for a session' })
    expect(length).toHaveDisplayValue('15 minutes')
  },
)
