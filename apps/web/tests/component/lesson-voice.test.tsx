import { cleanup, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { device, voice } from './device-voice'
import { player } from './our-voice'
import { open, says } from './lesson-page'

const named = (name: string, more: Partial<SpeechSynthesisVoice> = {}) =>
  voice('en-GB', { name, voiceURI: name, ...more })
const HAZEL = named('Microsoft Hazel - English (United Kingdom)', { default: true })
const SUSAN = named('Microsoft Susan - English (United Kingdom)')
const FAR = named('Far', { localService: false })
const SAMPLE = 'Hello. This is how I read your lesson.'
const QUESTION = 'Compare one third and one sixth.'
const press = async (name: string) => userEvent.click(await screen.findByRole('button', { name }))
const settings = () => press('Voice and speed')
const offered = (name: string) => within(screen.getByRole('group', { name })).getAllByRole('button')
const names = (name: string) => offered(name).map((one) => one.textContent)
const chosen = (name: string) =>
  offered(name)
    .filter((one) => one.getAttribute('aria-pressed') === 'true')
    .map((one) => one.textContent)
const speedIs = (speed: unknown) => says({ letters: 'large', one_at_a_time: false, speed })

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  localStorage.clear()
})

test('a child hears a voice, and it is the one that reads from now on', async () => {
  const { said, finish, synthesis } = device(HAZEL, SUSAN)
  const { sent, leave } = open({})
  await settings()
  expect(synthesis.speak).not.toHaveBeenCalled()
  expect(chosen('Voice')).toEqual(['1. Hazel'])
  await press('2. Susan')
  expect(said).toEqual([[SAMPLE, SUSAN.name]])
  expect(chosen('Voice')).toEqual(['2. Susan'])
  finish()
  await press('Listen')
  expect(said.at(-1)).toEqual([QUESTION, SUSAN.name])
  // The server does not learn which voices this device has.
  expect(sent('view_choose')).toEqual([])
  leave()

  open({})
  await press('Listen')
  expect(said.at(-1)).toEqual([QUESTION, SUSAN.name])
})

test('each language has its voice', async () => {
  const french = ['Hortense', 'Paul'].map((name) => voice('fr-FR', { name, voiceURI: name }))
  const { said, finish } = device(HAZEL, SUSAN, ...french)
  const { leave } = open({ locale: 'fr' })
  await press('Voix et vitesse')
  expect(names('Voix')).toEqual(['1. Hortense', '2. Paul'])
  await press('2. Paul')
  expect(said).toEqual([['Bonjour. Voilà comment je lis ta leçon.', 'Paul']])
  finish()
  leave()
  const english = open({})
  await press('Listen')
  expect(said.at(-1)).toEqual([QUESTION, HAZEL.name])
  await settings()
  await press('2. Susan')
  english.leave()
  // The one that was chosen for French is still there.
  open({ locale: 'fr' })
  await press('Écouter')
  expect(said.at(-1)?.[1]).toBe('Paul')
})

test.each([
  ['slow', 'Slowly', 0.6],
  ['quick', 'Faster', 1.5],
])('a child hears a speed, and finds it again (%s)', async (speed, name, rate) => {
  const { rates, said, finish } = device(HAZEL)
  const { sent, leave } = open({ view: [speedIs('usual')], keepView: [speedIs(speed)] })
  await press('Speed')
  expect(chosen('Speed')).toEqual(['As usual'])
  await press(name)
  expect(said).toEqual([[SAMPLE, HAZEL.name]])
  expect(rates).toEqual([rate])
  expect(chosen('Speed')).toEqual([name])
  finish()
  // The letters stay as they were, and nothing of this is about the lesson.
  expect(sent('view_choose')).toMatchObject([{ letters: 'large', one_at_a_time: false, speed }])
  expect(sent('lesson_get')).toHaveLength(1)
  expect(screen.queryByRole('alert')).toBeNull()
  leave()

  open({ view: [speedIs(speed)] })
  await press('Listen')
  expect(rates.at(-1)).toBe(rate)
})

test('as usual is as the voice speaks', async () => {
  const { rates } = device(HAZEL)
  open({ view: [speedIs('usual')] })
  await press('Listen')
  expect(rates).toEqual([1])
})

test('larger letters keep the speed', async () => {
  device(HAZEL)
  const { sent } = open({ view: [speedIs('slow')], keepView: [speedIs('slow')] })
  await press('Very large letters')
  expect(sent('view_choose')).toMatchObject([{ letters: 'largest', speed: 'slow' }])
})

test.each([undefined, 'snail'])(
  'a speed that the page does not know is usual (%s)',
  async (speed) => {
    const { rates } = device(HAZEL)
    open({ view: [speedIs(speed)] })
    await press('Listen')
    expect(rates).toEqual([1])
    // The rest of the choice is still obeyed.
    expect(document.documentElement.dataset.letters).toBe('large')
  },
)

test.each([
  ['is gone', [HAZEL]],
  ['is now remote', [HAZEL, { ...SUSAN, localService: false }]],
  ['now speaks another language', [HAZEL, { ...SUSAN, lang: 'fr-FR' }]],
])('the chosen voice %s: the first one of the device reads', async (_case, later) => {
  const { said, arrives, finish } = device(HAZEL, SUSAN)
  open({})
  await settings()
  await press('2. Susan')
  finish()
  arrives(...later)
  await press('Listen')
  expect(said.at(-1)).toEqual([QUESTION, HAZEL.name])
})

test('a remote voice is not offered', async () => {
  device(FAR, HAZEL, SUSAN)
  open({})
  await settings()
  expect(names('Voice')).toEqual(['1. Hazel', '2. Susan'])
})

test('with one voice there is nothing to choose but the speed', async () => {
  const { arrives } = device(HAZEL)
  open({})
  await press('Speed')
  expect(screen.queryByRole('group', { name: 'Voice' })).toBeNull()
  expect(names('Speed')).toEqual(['Slowly', 'As usual', 'Faster'])
  // The list of a browser can grow while it is open.
  arrives(HAZEL, SUSAN)
  expect(names('Voice')).toHaveLength(2)
})

test('six voices are enough, and the one that reads by itself is the first', async () => {
  device(...['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'].map((name) => named(name)), HAZEL)
  open({})
  await settings()
  expect(names('Voice')).toEqual(['1. Hazel', '2. A', '3. B', '4. C', '5. D', '6. E'])
})

test('a voice and the lesson are never heard together', async () => {
  const { begins, synthesis, texts } = device(HAZEL, SUSAN)
  open({ keepView: [speedIs('slow')] })
  await settings()
  await press('Listen')
  begins()
  expect(document.querySelectorAll('[data-saying]')).toHaveLength(1)
  await press('2. Susan')
  expect(synthesis.cancel).toHaveBeenCalledTimes(1)
  expect(document.querySelectorAll('[data-saying]')).toHaveLength(0)
  // It is the sentence that speaks now: the lesson can be asked for again.
  await press('Listen')
  expect(synthesis.cancel).toHaveBeenCalledTimes(2)
  await press('Slowly')
  expect(synthesis.cancel).toHaveBeenCalledTimes(3)
  expect(texts()).toEqual([QUESTION, SAMPLE, QUESTION, SAMPLE])
  expect(screen.queryByRole('alert')).toBeNull()
  expect(screen.getByRole('button', { name: 'Listen' })).toBeVisible()
})

test('a child in a hurry goes from voice to voice', async () => {
  const { said, begins, synthesis } = device(HAZEL, SUSAN)
  open({})
  await settings()
  await press('2. Susan')
  begins()
  await press('1. Hazel')
  expect(chosen('Voice')).toEqual(['1. Hazel'])
  expect(synthesis.cancel).toHaveBeenCalledTimes(1)
  expect(said).toEqual([
    [SAMPLE, SUSAN.name],
    [SAMPLE, HAZEL.name],
  ])
})

test('leaving stops the sentence of a voice too', async () => {
  const { begins, synthesis } = device(HAZEL, SUSAN)
  const { leave } = open({})
  await settings()
  await press('2. Susan')
  begins()
  leave()
  expect(synthesis.cancel).toHaveBeenCalledTimes(1)
})

test('a voice that says nothing is not hidden, and another one can be tried', async () => {
  const { ends } = device(HAZEL, SUSAN)
  open({})
  await settings()
  await press('2. Susan')
  ends()
  expect(await screen.findByRole('alert')).toHaveTextContent(/This voice does not work right now/)
  await press('1. Hazel')
  expect(screen.queryByRole('alert')).toBeNull()
})

test('a browser that refuses to keep anything still obeys during the visit', async () => {
  const refuse = () => {
    throw new DOMException('no', 'SecurityError')
  }
  vi.spyOn(Storage.prototype, 'getItem').mockImplementation(refuse)
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(refuse)
  const { said, finish } = device(HAZEL, SUSAN)
  open({})
  await settings()
  await press('2. Susan')
  expect(chosen('Voice')).toEqual(['2. Susan'])
  finish()
  await press('Listen')
  expect(said.at(-1)).toEqual([QUESTION, SUSAN.name])
})

test('the choices are put away until they are asked for, and again after', async () => {
  device(HAZEL, SUSAN)
  open({})
  const button = await screen.findByRole('button', { name: 'Voice and speed' })
  expect(button).toHaveAttribute('aria-expanded', 'false')
  expect(screen.queryByRole('group', { name: 'Speed' })).toBeNull()
  await userEvent.click(button)
  expect(button).toHaveAttribute('aria-expanded', 'true')
  expect(button).toHaveFocus()
  await userEvent.click(button)
  expect(screen.queryByRole('group', { name: 'Speed' })).toBeNull()
})

test('without a voice of this device, there is a speed to choose, and a remote voice is no choice', async () => {
  device(FAR)
  const ours = player()
  const { said } = open({ keepView: [speedIs('slow')] })
  await press('Speed')
  expect(screen.queryByRole('group', { name: 'Voice' })).toBeNull()
  await press('Slowly')
  await ours.begins()
  expect(said()).toEqual([{ text: SAMPLE, language: 'en' }])
  expect(ours.made.at(-1)?.playbackRate).toBe(0.75)
})

test('a voice that was chosen and says nothing is not replaced by another one', async () => {
  // The child would believe that they heard the one that they touched.
  const { ends } = device(HAZEL, SUSAN)
  player()
  const { said } = open({})
  await settings()
  await press('2. Susan')
  ends()
  expect(await screen.findByRole('alert')).toBeVisible()
  expect(said()).toEqual([])
})
