import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { challenge, form, LEO, MIA, open, pick, repair, said } from './brief-page'

test('writes the answers of one child for one subject', async () => {
  const asked = open({
    [`GET ${LEO}`]: [() => said()],
    [`PUT ${LEO}/mathematics`]: [() => Response.json(challenge)],
  })
  const brief = await form()
  expect(await brief.findByText('Nothing written yet.')).toBeVisible()
  await pick(brief, 'Start with', 'A challenge')
  await pick(brief, 'When stuck, first give', 'A question')
  await pick(brief, 'Time for a session', '15 minutes')
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(await brief.findByText('Written down.')).toBeVisible()
  expect(brief.getByRole('button', { name: 'Write it down' })).toHaveFocus()
  const { pace, first_help, minutes } = challenge
  const answers = { pace, first_help, minutes, until: null, paused: false }
  expect(asked('PUT')).toEqual([[`${LEO}/mathematics`, { after: null, ...answers }]])
})

test('does not send an answer that is not complete', async () => {
  const asked = open({ [`GET ${LEO}`]: [() => said()] })
  const brief = await form()
  await brief.findByText('Nothing written yet.')
  await pick(brief, 'Start with', 'A challenge')
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(brief.getByRole('combobox', { name: 'Time for a session' })).toBeInvalid()
  expect(asked('PUT')).toEqual([])
})

test('shows what is written for each child and each subject, never mixed', async () => {
  open(
    { [`GET ${LEO}`]: [() => said(challenge)], [`GET ${MIA}`]: [() => said(repair)] },
    { locale: 'fr' },
  )
  const brief = await form('Comment commencer une leçon\u00a0?')
  const start = () => brief.getByRole('combobox', { name: 'Commencer par' })
  expect(await brief.findByText('C’est noté.')).toBeVisible()
  expect(start()).toHaveDisplayValue('Un défi')
  await pick(brief, 'Matière', 'Sciences')
  expect(brief.getByText('Rien de noté encore.')).toBeVisible()
  expect(start()).toHaveDisplayValue('Choisir…')
  await pick(brief, 'Matière', 'Maths')
  await pick(brief, 'Enfant', 'Mia')
  expect(brief.getByRole('combobox', { name: 'Enfant' })).toHaveFocus()
  expect(await brief.findByText('C’est noté.')).toBeVisible()
  expect(start()).toHaveDisplayValue('Ce qui manque')
  expect(brief.getByRole('combobox', { name: 'Durée d’une séance' })).toHaveDisplayValue(
    '10 minutes',
  )
})

test('says when somebody else changed the answer, and shows theirs', async () => {
  const conflict = () => Response.json({ code: 'brief_changed' }, { status: 409 })
  const asked = open({
    [`GET ${LEO}`]: [() => said(challenge), () => said(repair)],
    [`PUT ${LEO}/mathematics`]: [conflict, () => Response.json(repair)],
  })
  const brief = await form()
  await brief.findByText('Written down.')
  await pick(brief, 'Time for a session', '30 minutes')
  expect(brief.getByText('Not written down yet.')).toBeVisible()
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(await brief.findByRole('alert')).toHaveTextContent(/changed somewhere else/)
  expect(brief.getByRole('combobox', { name: 'Time for a session' })).toHaveDisplayValue(
    '10 minutes',
  )
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(await brief.findByText('Written down.')).toBeVisible()
  expect(asked('PUT')[1]).toEqual([
    `${LEO}/mathematics`,
    expect.objectContaining({ after: repair.version }),
  ])
})

test('keeps what was chosen when there is no clear answer', async () => {
  open({
    [`GET ${LEO}`]: [() => said(challenge)],
    [`PUT ${LEO}/mathematics`]: [() => new Response('', { status: 502 })],
  })
  const brief = await form()
  await brief.findByText('Written down.')
  await pick(brief, 'Time for a session', '30 minutes')
  await userEvent.click(brief.getByRole('button', { name: 'Write it down' }))
  expect(await brief.findByRole('alert')).toHaveTextContent(/no clear answer/)
  expect(brief.getByRole('combobox', { name: 'Time for a session' })).toHaveDisplayValue(
    '30 minutes',
  )
  expect(brief.queryByText('Written down.')).toBeNull()
})

test('erases an answer', async () => {
  const asked = open({
    [`GET ${LEO}`]: [() => said(challenge)],
    [`DELETE ${LEO}/mathematics`]: [() => new Response(null, { status: 204 })],
  })
  const brief = await form()
  await userEvent.click(await brief.findByRole('button', { name: 'Erase' }))
  expect(await brief.findByText('Nothing written yet.')).toBeVisible()
  expect(brief.queryByRole('button', { name: 'Erase' })).toBeNull()
  expect(asked('DELETE')).toEqual([[`${LEO}/mathematics`, null]])
})

test.each([
  ['a failure', () => new Response('', { status: 503 })],
  ['another shape', () => said({ ...challenge, minutes: 'long' })],
  ['an unknown choice', () => said({ ...challenge, pace: 'other' })],
])('never shows %s as an empty answer', async (_, answer) => {
  open({ [`GET ${LEO}`]: [answer] })
  const brief = await form()
  expect(await brief.findByText('Impossible to say.')).toBeVisible()
  expect(brief.queryByRole('button', { name: 'Write it down' })).toBeNull()
})

test('asks nothing before there is a child', async () => {
  open({}, { profiles: [] })
  expect(await screen.findByText('Nobody yet.')).toBeVisible()
  expect(screen.queryByRole('region', { name: 'How should a lesson start?' })).toBeNull()
})
