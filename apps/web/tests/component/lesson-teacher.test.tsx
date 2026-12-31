import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import {
  at,
  chose,
  confirm,
  cut,
  cuts,
  open,
  pick,
  question,
  says,
  type Reply,
} from './lesson-page'

const HELPED = at(1, null, question(3, 6, 'strips', 'strips', true))
const WRONG = at(2, 'incorrect', question(3, 6, 'strips'), 'asking', 'waiting')
const PICO = { id: 'pico', name: 'Pico', about: 'A thing.', opening: 'Draw.', chosen: true }
const askHelp = async () =>
  userEvent.click(await screen.findByRole('button', { name: 'Help me first' }))
const tip = () => screen.queryByText(/says where to look/)

test('the teacher is there, and says nothing before the strips', async () => {
  const { page, sent } = open({ teachers: [chose('Pico')], help: [says(HELPED)] })
  expect(await screen.findByText('You chose Pico.')).toBeVisible()
  expect(await screen.findByRole('radiogroup')).toBeVisible()
  expect(page.querySelectorAll('.companion svg path').length).toBeGreaterThan(0)
  expect(tip()).toBeNull()
  expect(screen.queryByText(/says how to start/)).toBeNull()
  expect(sent('teacher_list')).toEqual([{ locale: 'en' }])

  await askHelp()
  expect(await screen.findByText(/^Here are the strips/)).toBeVisible()
  expect(tip()).toHaveTextContent('Pico’s tip: Pico says where to look.')
  expect(cuts(page)).toBe(2)
  expect(screen.getByText('You chose Pico.')).toBeVisible()
})

test('the tip leaves with the strips', async () => {
  open({
    teachers: [chose('Lina')],
    get: [says({ session: HELPED })],
    submit: [says(at(2, 'assisted_correct', question(8, 4)))],
  })
  expect(await screen.findByText(/Lina says where to look/)).toBeVisible()
  await pick(/first strip/)
  await confirm()
  await userEvent.click(await screen.findByRole('button', { name: 'Go on' }))
  expect(await screen.findByRole('radiogroup')).toHaveAccessibleName('Compare 1/8 and 1/4.')
  expect(tip()).toBeNull()
  expect(screen.getByText('You chose Lina.')).toBeVisible()
})

test('a child says how they chose before the tip', async () => {
  open({ teachers: [chose('Bo')], get: [says({ session: WRONG })] })
  expect(await screen.findByText('You chose Bo.')).toBeVisible()
  const nothing = await screen.findByRole('button', { name: 'Go on without saying' })
  expect(tip()).toBeNull()
  await userEvent.click(nothing)
  expect(tip()).toHaveTextContent('Bo says where to look.')
})

test.each<[string, Reply]>([
  ['no teacher is chosen', chose(null)],
  ['the server is down', () => new Response('', { status: 502 })],
  ['the network is cut', cut],
  ['the answer has another shape', says({ teachers: [{ id: 'bo', name: 'Bo', chosen: true }] })],
  ['the chosen teacher has no tip', says({ teachers: [PICO] })],
  ['the teachers never come', () => new Promise<Response>(() => undefined)],
])('the lesson is complete when %s', async (_case, teachers) => {
  const { page } = open({ teachers: [teachers], help: [says(HELPED)] })
  await askHelp()
  expect(await screen.findByText(/^Here are the strips/)).toBeVisible()
  expect(cuts(page)).toBe(2)
  expect(within(page).queryByText(/You chose|tip/)).toBeNull()
  expect(page.querySelector('.companion')).toBeNull()
  expect(screen.queryByRole('alert')).toBeNull()
})
