import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import { App } from '../../src/app/App'

const SPACE = '019b0000-0000-7000-8000-000000000001'
const PROFILES = `/api/v1/workspaces/${SPACE}/profiles`
const leo = { id: '019b0000-0000-7000-8000-00000000000a', alias: 'Léo' }
const mia = { id: '019b0000-0000-7000-8000-00000000000b', alias: 'Mia' }
const me = {
  id: 'someone',
  acting_as: 'adult',
  workspaces: [{ id: SPACE, kind: 'family', role: 'guardian' }],
  profile: null,
}
const FLOUR = 'A recipe for 4 people uses 300 g of flour.'
const reply = (over: object = {}) => ({
  statement: FLOUR,
  ask: 'How many people?',
  said: '8',
  helped: false,
  observation: 'incorrect',
  by_assistant: false,
  ...over,
})
const run = (state: string, ...answers: unknown[]) => ({
  started_at: '2026-12-31T09:05:00Z',
  state,
  answers,
})

async function open(of: Record<string, unknown>, locale: 'en' | 'fr' = 'en') {
  vi.stubGlobal(
    'fetch',
    vi.fn<typeof globalThis.fetch>(async (address) => {
      if (address === '/api/v1/auth/session') return Response.json({ signed_in: true })
      if (address === '/api/v1/me') return Response.json(me)
      if (address === PROFILES) return Response.json([leo, mia])
      if (address === '/api/v1/assistant') return Response.json({ profile_id: null })
      for (const [id, body] of Object.entries(of)) {
        if (address === `${PROFILES}/${id}/problems?locale=${locale}`) return Response.json(body)
      }
      return Response.json(/\/(skills|lessons)$/.test(address as string) ? [] : { status: 'ok' })
    }),
  )
  render(<App locale={locale} />)
  const name = locale === 'en' ? 'What was done' : 'Ce qui a été fait'
  return within(await screen.findByRole('region', { name }))
}

test('writes each answer to a problem as a fact, behind a gesture', async () => {
  const records = await open({
    [leo.id]: [
      run(
        'done',
        reply(),
        reply({ ask: 'How much for one?', said: null, observation: 'not_observed' }),
        reply({ said: '9', helped: true, observation: 'assisted_correct' }),
        reply({ said: '12', helped: true, by_assistant: true }),
        reply({ said: null, helped: true, observation: 'not_observed' }),
        reply({
          statement: 'There is fruit too.',
          ask: 'What stops?',
          said: 'The fruit',
          observation: 'independent_correct',
        }),
      ),
    ],
  })
  const summary = await records.findByText(/Each answer was found/)
  expect(records.getByText(/Answered “8”/)).not.toBeVisible()
  await userEvent.click(summary)
  expect(records.getAllByRole('listitem').map((one) => one.textContent)).toEqual([
    `${FLOUR}How many people? Answered “8”. This is not the answer.`,
    'How much for one? Said “I don’t know”.',
    'How many people? With the help, answered “9”. This is the answer.',
    'How many people? With the help, answered “12”. This is not the answer. Sent by a connected application.',
    'How many people? With the help, said “I don’t know”.',
    'There is fruit too.What stops? Answered “The fruit”. This is the answer.',
  ])
  expect(records.getByText(/page of the child says that you can read/)).toBeVisible()
  expect(records.getByText('No lesson yet.')).toBeVisible()
})

test.each([
  ['asking', 'Not finished yet.'],
  ['to_see_again', 'Stopped, to see again another day.'],
])('says how it ended: %s', async (state, words) => {
  const records = await open({ [leo.id]: [run(state, reply())] })
  expect(await records.findByText(new RegExp(words))).toBeVisible()
})

test('nothing passes from one child to the other', async () => {
  const records = await open({ [leo.id]: [run('done', reply())], [mia.id]: [] })
  expect(await records.findByText(/Each answer was found/)).toBeVisible()
  await userEvent.selectOptions(records.getByRole('combobox', { name: 'Child' }), 'Mia')
  expect(await records.findByText('No answer to the problem yet.')).toBeVisible()
  expect(records.queryByText(/Each answer was found/)).toBeNull()
})

test.each([
  {},
  [run('weak', reply())],
  [{ ...run('done', reply()), started_at: 'soon' }],
  [run('done', reply({ said: 8 }))],
  [run('done', reply({ statement: null }))],
  [run('done', reply({ ask: 1 }))],
  [run('done', reply({ helped: 'yes' }))],
  [run('done', reply({ observation: 'good' }))],
  [run('done', reply({ by_assistant: 0 }))],
  [{ ...run('done'), answers: null }],
])('what is not exact never looks like no answer: %j', async (body) => {
  const records = await open({ [leo.id]: body })
  expect(await records.findByText('The answers to the problem cannot be shown.')).toBeVisible()
  expect(records.getByText('No lesson yet.')).toBeVisible()
})

test('in French', async () => {
  const records = await open({ [leo.id]: [run('done', reply({ helped: true }))] }, 'fr')
  await userEvent.click(await records.findByText(/Chaque réponse a été trouvée/))
  expect(records.getByText(/Avec l’aide, a répondu « 8 »/)).toBeVisible()
})
