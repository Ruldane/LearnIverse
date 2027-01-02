import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { askOurs } from '../../src/features/voice/api/ours'
import { device, voice } from './device-voice'
import { player } from './our-voice'
import { at, confirm, cut, open, pick, question, says, sound } from './lesson-page'

const MUTE = /This voice does not work right now/
const QUESTION = 'Compare one third and one sixth.'
const listen = async () => userEvent.click(await screen.findByRole('button', { name: 'Listen' }))
const marked = () => [...document.querySelectorAll('[data-saying]')].map((one) => one.textContent)
const texts = (said: () => { text: string }[]) => said().map(({ text }) => text)

let ours: ReturnType<typeof player>
beforeEach(() => {
  ours = player()
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

test.each([
  ['cannot speak', undefined],
  ['has no voice', []],
  ['has a voice for another language only', [voice('fr-FR')]],
  ['has only a remote voice', [voice('en-US', { localService: false, default: true })]],
])('the lesson is heard when the device %s', async (_case, voices) => {
  const near = voices && device(...voices)
  const { said, page } = open({})
  await screen.findByText('Compare 1/3 and 1/6.')
  // Never without a touch.
  expect(said()).toEqual([])
  await listen()
  const passages = [
    ['Compare 1/3 and 1/6.', QUESTION],
    ['1/3 of the first strip', 'one third of the first strip'],
    ['1/6 of the second strip', 'one sixth of the second strip'],
    ['I don’t know', 'I don’t know'],
  ]
  for (const [written] of passages) {
    await ours.ready()
    expect(marked()).toEqual([])
    await ours.begins()
    expect(marked()).toEqual([written])
    ours.ends()
  }
  expect(said()).toEqual(passages.map(([, text]) => ({ text, language: 'en' })))
  expect(screen.getByRole('button', { name: 'Listen' })).toBeVisible()
  expect(page.querySelector('[data-saying]')).toBeNull()
  expect(near?.said ?? []).toEqual([])
  // Nothing of what was heard stays.
  expect(ours.erased).toHaveLength(4)
})

test('the next passage is asked for while this one is heard, and no other', async () => {
  const { said } = open({})
  await listen()
  await ours.ready()
  expect(texts(said)).toEqual([QUESTION])
  await ours.begins()
  expect(texts(said)).toEqual([QUESTION, 'one third of the first strip'])
  ours.ends()
  await ours.begins()
  expect(said()).toHaveLength(3)
})

test.each([
  ['slow', 0.75],
  ['usual', 1],
  ['quick', 1.25],
])('the speed of the child is obeyed (%s)', async (speed, rate) => {
  open({ view: [says({ letters: 'usual', one_at_a_time: false, speed })] })
  await listen()
  await ours.begins()
  ours.ends()
  await ours.begins()
  expect(ours.made.map(({ playbackRate }) => playbackRate)).toEqual([rate, rate])
})

test('"Stop" is silence, and nobody waits for what comes next', async () => {
  const { said, dropped } = open({ speech: [sound, () => new Promise<Response>(() => undefined)] })
  await listen()
  await ours.begins()
  expect(ours.playing()).toBe(1)
  await userEvent.click(screen.getByRole('button', { name: 'Stop' }))
  expect(ours.playing()).toBe(0)
  expect(marked()).toEqual([])
  expect(dropped()).toEqual([true, true])
  // A player can say that it ended after it was stopped.
  ours.ends()
  expect(said()).toHaveLength(2)
  expect(screen.queryByRole('alert')).toBeNull()
})

test('a sound that arrives after "Stop" is not heard', async () => {
  let arrive: (said: Response) => void = () => undefined
  open({ speech: [() => new Promise<Response>((done) => (arrive = done))] })
  await listen()
  await userEvent.click(screen.getByRole('button', { name: 'Stop' }))
  await act(async () => {
    arrive(new Response('RIFF'))
    await new Promise((done) => setTimeout(done, 20))
  })
  expect(ours.playing()).toBe(0)
  expect(ours.made.every(({ src }) => !src)).toBe(true)
  expect(screen.queryByRole('alert')).toBeNull()
})

test('an answer is silence: the words are no longer there', async () => {
  open({ submit: [says(at(2, 'independent_correct', question(8, 4)))] })
  await listen()
  await ours.begins()
  await pick(/first strip/)
  expect(ours.playing()).toBe(1)
  await confirm()
  await screen.findByText('Yes, that’s it.')
  await vi.waitFor(() => expect(ours.playing()).toBe(0))
})

test('leaving is silence', async () => {
  const { leave } = open({})
  await listen()
  await ours.begins()
  fireEvent(window, new Event('pagehide'))
  expect(ours.playing()).toBe(0)
  await listen()
  await ours.begins()
  leave()
  expect(ours.playing()).toBe(0)
})

test.each([
  ['is stopped', says({ code: 'unavailable' }, 503)],
  ['does not know who asks', says({ code: 'not_signed_in' }, 401)],
  ['cannot be reached', cut],
])('our voice %s: the page says it, and it can be tried again', async (_case, reply) => {
  const { said } = open({ speech: [reply, sound] })
  await listen()
  expect(await screen.findByRole('alert')).toHaveTextContent(MUTE)
  expect(said()).toHaveLength(1)
  expect(screen.getByText('Compare 1/3 and 1/6.')).toBeVisible()
  await listen()
  expect(screen.queryByRole('alert')).toBeNull()
  await ours.begins()
  expect(marked()).toEqual(['Compare 1/3 and 1/6.'])
})

test('a browser that refuses to play, or that cannot, says it', async () => {
  const { leave } = open({})
  await listen()
  await ours.ready()
  ours.fails()
  expect(await screen.findByRole('alert')).toHaveTextContent(MUTE)
  leave()
  ours.refuse()
  open({})
  await listen()
  expect(await screen.findByRole('alert')).toHaveTextContent(MUTE)
})

test.each([
  ['refuses', says({}, 503)],
  ['is cut', cut],
])('a voice that %s in the middle does not go on in silence', async (_case, reply) => {
  open({ speech: [sound, reply] })
  await listen()
  await ours.begins()
  expect(screen.queryByRole('alert')).toBeNull()
  ours.ends()
  expect(await screen.findByRole('alert')).toHaveTextContent(MUTE)
  expect(marked()).toEqual([])
})

test('a voice that never answers is given up, and one that plays has all its time', async () => {
  const { leave, dropped } = open({ speech: [() => new Promise<Response>(() => undefined)] })
  const button = await screen.findByRole('button', { name: 'Listen' })
  vi.useFakeTimers()
  fireEvent.click(button)
  act(() => void vi.advanceTimersByTime(14_000))
  expect(screen.queryByRole('alert')).toBeNull()
  act(() => void vi.advanceTimersByTime(2_000))
  expect(screen.getByRole('alert')).toHaveTextContent(MUTE)
  expect(dropped()).toEqual([true])
  leave()
  vi.useRealTimers()
  open({})
  const again = await screen.findByRole('button', { name: 'Listen' })
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
  fireEvent.click(again)
  for (let turn = 0; turn < 20; turn++) await act(() => Promise.resolve())
  act(() => ours.made.at(-1)?.onplaying?.())
  act(() => void vi.advanceTimersByTime(60_000))
  expect(screen.queryByRole('alert')).toBeNull()
  expect(marked()).toHaveLength(1)
})

test('a device that finds its voice while our voice reads uses it for the next passage', async () => {
  const near = device()
  const { said } = open({})
  await listen()
  await ours.begins()
  near.arrives(voice('en-GB'))
  ours.ends()
  expect(near.texts()).toEqual(['one third of the first strip'])
  expect(ours.playing()).toBe(0)
  expect(said()).toHaveLength(2)
})

test('in French, our voice reads French', async () => {
  device(voice('en-GB'))
  const { said } = open({ locale: 'fr' })
  await userEvent.click(await screen.findByRole('button', { name: 'Écouter' }))
  await ours.begins()
  expect(said()[1]).toEqual({ text: 'un tiers de la première bande', language: 'fr' })
})

test('a network that is cut gives no sound, and breaks nothing', async () => {
  vi.stubGlobal('fetch', vi.fn(cut))
  await expect(askOurs('one', 'en', new AbortController().signal)).resolves.toBeNull()
})
