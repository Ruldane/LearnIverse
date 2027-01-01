import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { challenge, form, LEO, leo, open, PROFILES, repair, said } from './brief-page'

const TODAY = `GET ${PROFILES}/${leo.id}/today`
const PUT = `PUT ${LEO}/mathematics`
const GET = `GET ${LEO}`
const proposal = {
  pace: 'steady',
  because: 'found_again',
  days: 3,
  since: '2027-01-04',
  problem: 'chocolate',
  lesson: 'pizzas',
}
const used = {
  problem: 'biscuits',
  lesson: 'strips',
  because: 'said',
  pace: 'rebuild',
  waiting: false,
  proposal: null as unknown,
}
const today = (over: object = {}) => Response.json({ ...used, proposal, ...over })
const steady = { ...repair, pace: 'steady', version: 'v3' }
const NAME = 'A change to think about'
const group = async (name = NAME) => within(await screen.findByRole('group', { name }))

test('an adult reads the facts, then what the change gives', async () => {
  const asked = open({ [GET]: [() => said(repair)], [TODAY]: [() => today()] })
  const change = await group()
  expect(
    change.getByText(
      'Last written on January 4, 2027: “What was missed”. Since then, the lesson was found without help on 3 days, far enough apart.',
    ),
  ).toBeVisible()
  expect(change.getByText('With “The class lesson” instead:')).toBeVisible()
  expect(change.getAllByRole('definition').map((one) => one.textContent)).toEqual([
    'Chocolate for six people.',
    'It starts with pizzas and closer numbers.',
  ])
  expect(change.getByText(/Nothing changes before you choose/)).toBeVisible()
  expect(asked('PUT')).toEqual([])
})

test('the other reason is a stop, on several days', async () => {
  const stopped = { ...proposal, because: 'stopped', days: 2, lesson: 'strips' }
  open({
    [GET]: [() => said(challenge)],
    [TODAY]: [() => today({ pace: 'accelerate', because: 'stopped', proposal: stopped })],
  })
  const change = await group()
  expect(
    change.getByText(
      'Last written on January 4, 2027: “A challenge”. Since then, the last lessons stopped before the end, on 2 days.',
    ),
  ).toBeVisible()
})

test.each([
  ['Change to “The class lesson”', 'steady'],
  ['Keep “What was missed”', 'rebuild'],
])('one gesture decides, and nothing else is changed: %s', async (button, pace) => {
  const until = '2999-01-12'
  const asked = open({
    [GET]: [() => said({ ...repair, until }, { ...challenge, subject: 'science' })],
    [TODAY]: [() => today(), () => today({ proposal: null })],
    [PUT]: [() => Response.json({ ...steady, pace, until })],
  })
  await userEvent.click((await group()).getByRole('button', { name: button }))
  await waitFor(() => expect(screen.queryByRole('group', { name: NAME })).toBeNull())
  const { first_help, minutes, version } = repair
  expect(asked('PUT')).toEqual([
    [`${LEO}/mathematics`, { after: version, pace, first_help, minutes, until, paused: false }],
  ])
  const brief = await form()
  expect(brief.getByLabelText('Start with')).toHaveValue(pace)
  expect(brief.getByRole('button', { name: 'Write it down' })).toHaveFocus()
})

test('what is being chosen for another subject stays there', async () => {
  const asked = open({
    [GET]: [() => said(repair)],
    [TODAY]: [() => today(), () => today({ proposal: null })],
    [PUT]: [() => Response.json(steady)],
  })
  const brief = await form()
  await group()
  await userEvent.selectOptions(brief.getByLabelText('Subject'), 'Science')
  await userEvent.selectOptions(brief.getByLabelText('Start with'), 'A challenge')
  await userEvent.click((await group()).getByRole('button', { name: /^Change to/ }))
  await waitFor(() => expect(screen.queryByRole('group', { name: NAME })).toBeNull())
  expect(asked('PUT')[0]?.[0]).toBe(`${LEO}/mathematics`)
  expect(brief.getByLabelText('Start with')).toHaveValue('accelerate')
})

test('accepting wins over another start that was being chosen', async () => {
  open({
    [GET]: [() => said(repair)],
    [TODAY]: [() => today(), () => today({ proposal: null })],
    [PUT]: [() => Response.json(steady)],
  })
  const brief = await form()
  await group()
  await userEvent.selectOptions(brief.getByLabelText('Start with'), 'A challenge')
  await userEvent.click((await group()).getByRole('button', { name: /^Change to/ }))
  await waitFor(() => expect(screen.queryByRole('group', { name: NAME })).toBeNull())
  expect(brief.getByLabelText('Start with')).toHaveValue('steady')
  expect(brief.getByText('Written down.')).toBeVisible()
})

test('keeping what is written does not lose what is being chosen', async () => {
  open({
    [GET]: [() => said(repair)],
    [TODAY]: [() => today(), () => today({ proposal: null })],
    [PUT]: [() => Response.json({ ...repair, version: 'v3' })],
  })
  const brief = await form()
  await group()
  await userEvent.selectOptions(brief.getByLabelText('Time for a session'), '30')
  await userEvent.click((await group()).getByRole('button', { name: /^Keep/ }))
  await waitFor(() => expect(screen.queryByRole('group', { name: NAME })).toBeNull())
  expect(brief.getByLabelText('Time for a session')).toHaveValue('30')
  expect(brief.getByText('Not written down yet.')).toBeVisible()
})

test('without a clear answer, the proposal stays and the page says so', async () => {
  const asked = open({
    [GET]: [() => said(repair)],
    [TODAY]: [() => today()],
    [PUT]: [() => Promise.reject(new TypeError('offline'))],
  })
  await userEvent.click((await group()).getByRole('button', { name: /^Change to/ }))
  expect(await screen.findByRole('alert')).toHaveTextContent('There was no clear answer.')
  expect((await group()).getByRole('button', { name: /^Change to/ })).toBeEnabled()
  expect(asked('PUT')).toHaveLength(1)
})

test('two quick gestures send one change', async () => {
  let answer: (said: Response) => void = () => undefined
  const asked = open({
    [GET]: [() => said(repair)],
    [TODAY]: [() => today(), () => today({ proposal: null })],
    [PUT]: [() => new Promise<Response>((done) => (answer = done))],
  })
  const change = await group()
  await userEvent.click(change.getByRole('button', { name: /^Change to/ }))
  const keep = change.getByRole('button', { name: /^Keep/ })
  expect(keep).toHaveAttribute('aria-disabled', 'true')
  await userEvent.click(keep)
  answer(Response.json(steady))
  await waitFor(() => expect(screen.queryByRole('group', { name: NAME })).toBeNull())
  expect(asked('PUT')).toHaveLength(1)
})

test.each([
  { ...proposal, pace: 'slow' },
  { ...proposal, because: 'weak' },
  { ...proposal, days: '2' },
  { ...proposal, since: 'soon' },
  { ...proposal, problem: 'later' },
  { ...proposal, lesson: 'cubes' },
  undefined,
])('a proposal that is not exact is not shown: %o', async (strange) => {
  open({ [GET]: [() => said(repair)], [TODAY]: [() => today({ proposal: strange })] })
  const read = await group('Used today in maths')
  expect(await read.findByText('This cannot be shown.')).toBeVisible()
  expect(screen.queryByRole('group', { name: NAME })).toBeNull()
})

test('in French, an adult reads the same', async () => {
  open({ [GET]: [() => said(repair)], [TODAY]: [() => today()] }, { locale: 'fr' })
  const change = await group('Un changement à envisager')
  expect(
    change.getByText(
      'Noté pour la dernière fois le 4 janvier 2027 : « Ce qui manque ». Depuis, la leçon a été réussie sans aide sur 3 jours assez espacés.',
    ),
  ).toBeVisible()
  expect(change.getByRole('button', { name: /^Garder «\sCe qui manque\s»$/ })).toBeVisible()
  expect(change.getByRole('button', { name: /^Passer à «\sLe cours en classe\s»$/ })).toBeVisible()
})
