import { act, cleanup, fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { microphone, noMicrophone } from './fake-microphone'
import { cut, open, says, type Reply } from './lesson-page'

const yes = says({ allows: 'trying' })
const no = says({ allows: 'nothing' })
const TAKEN = /An adult closed the microphone/
const UNSURE = /We cannot check now that an adult said yes/
const tries = () => screen.findByRole('button', { name: 'Try the microphone' })
const touch = async () => userEvent.click(await tries())
const stop = () => screen.findByRole('button', { name: 'Stop the microphone' })
const quiet = (time: number) => act(() => new Promise((done) => setTimeout(done, time)))
const level = () => document.querySelector<HTMLElement>('.level')?.dataset.level

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  Reflect.deleteProperty(navigator, 'mediaDevices')
  Reflect.deleteProperty(document, 'visibilityState')
})

test.each<[string, Reply]>([
  ['nobody allowed it', no],
  ['nobody knows', cut],
  ['the server is broken', says({}, 503)],
  ['something else is allowed', says({ allows: 'everything' })],
  ['an adult looks at the lesson', says({ code: 'no_active_profile' }, 409)],
])('there is no microphone when %s', async (_case, reply) => {
  const near = microphone()
  const { asks } = open({ microphone: [reply] })
  await screen.findByText('Compare 1/3 and 1/6.')
  await waitFor(() => expect(asks()).toBe(1))
  await act(async () => Promise.resolve())
  expect(screen.queryByRole('button', { name: /microphone/ })).toBeNull()
  expect(near.asked).toEqual([])
})

test('a child who is allowed speaks, sees that they are heard, and stops', async () => {
  const near = microphone()
  const { page } = open({ microphone: [yes] })
  await tries()
  // Never without a touch.
  expect(near.asked).toEqual([])
  await touch()
  await screen.findByText('The microphone is open. Say something.')
  expect(screen.getByText('Nothing is recorded, and nothing leaves this page.')).toBeVisible()
  expect(near.asked).toEqual([{ audio: true }])
  // A breath is not a voice, and silence is not under zero.
  near.speak(0.008)
  await waitFor(() => expect(level()).toBe('1'))
  near.speak(0)
  await waitFor(() => expect(level()).toBe('0'))
  await quiet(300)
  expect(level()).toBe('0')
  expect(screen.getByText('The microphone is open. Say something.')).toBeVisible()
  near.speak(1)
  await waitFor(() => expect(level()).toBe('5'))
  near.speak(0.1)
  await screen.findByText('It works: the microphone hears you.')
  await waitFor(() => expect(level()).toBe('4'))
  near.speak(0)
  await waitFor(() => expect(level()).toBe('0'))
  // Once heard, the sentence stays: a silence is not a fault.
  expect(screen.getByText('It works: the microphone hears you.')).toBeVisible()
  await userEvent.click(await stop())
  expect([near.open(), near.closed()]).toEqual([0, 1])
  expect(await tries()).toHaveFocus()
  expect(page.querySelector('.level')).toBeNull()
})

test('the bar goes down one step at a time, so that a short word is seen', async () => {
  const near = microphone()
  open({ microphone: [yes] })
  await touch()
  await stop()
  const seen: (string | undefined)[] = []
  const bar = document.querySelector('.level')
  const watching = new MutationObserver(() => seen.push(level()))
  if (bar) watching.observe(bar, { attributes: true })
  near.speak(0.1)
  await waitFor(() => expect(level()).toBe('4'))
  near.speak(0)
  await waitFor(() => expect(level()).toBe('0'))
  watching.disconnect()
  expect(seen).toEqual(['4', '3', '2', '1', '0'])
})

test('an adult takes it back in the middle: it closes, and the page says why', async () => {
  const near = microphone()
  const replies = [yes, yes, yes]
  open({ microphone: replies })
  await touch()
  await stop()
  expect(near.open()).toBe(1)
  replies.push(no)
  await waitFor(() => expect(near.open()).toBe(0), { timeout: 4_000 })
  const said = await screen.findByText(TAKEN)
  expect(said).toHaveFocus()
  expect(screen.queryByRole('button', { name: /microphone/ })).toBeNull()
  expect(screen.getByText('Compare 1/3 and 1/6.')).toBeVisible()
})

test.each<[string, Reply, RegExp]>([
  ['the network is cut', cut, UNSURE],
  ['the session ended', says({}, 401), UNSURE],
  ['the server says nothing', () => new Promise(() => undefined), UNSURE],
  ['something else is allowed', says({ allows: 'everything' }), UNSURE],
])('it closes when %s', async (_case, reply, why) => {
  const near = microphone()
  const replies = [yes, yes, yes]
  open({ microphone: replies })
  await touch()
  await stop()
  replies.push(reply)
  await waitFor(() => expect(near.open()).toBe(0), { timeout: 4_500 })
  expect(await screen.findByRole('alert')).toHaveTextContent(why)
  // The child can try again.
  expect(await tries()).toBeVisible()
})

test.each<[string, Reply, RegExp]>([
  ['taken back', no, TAKEN],
  ['not certain', cut, UNSURE],
])('a yes that is %s since the page came opens nothing', async (_case, reply, why) => {
  const near = microphone()
  open({ microphone: [yes, reply] })
  await touch()
  expect(await screen.findByText(why)).toBeVisible()
  expect(near.asked).toEqual([])
})

test('a yes that ends while the browser asks opens nothing that lasts', async () => {
  let agree = () => undefined as unknown
  const near = microphone({ when: new Promise((done) => (agree = () => done(null))) })
  open({ microphone: [yes, yes, no] })
  await touch()
  await screen.findByText(/Your browser can ask/)
  agree()
  // Asked again at once, and not a second later.
  expect(await screen.findByText(TAKEN, {}, { timeout: 600 })).toBeVisible()
  expect(near.open()).toBe(0)
})

test.each([
  ['stops', async () => userEvent.click(await stop())],
  ['leaves', async () => Promise.resolve(cleanup())],
])('a child who %s while the browser asks is not listened to', async (_case, go) => {
  let agree = () => undefined as unknown
  const near = microphone({ when: new Promise((done) => (agree = () => done(null))) })
  open({ microphone: [yes] })
  await touch()
  await screen.findByText(/Your browser can ask/)
  await go()
  agree()
  await waitFor(() => expect(near.tracks).toHaveLength(1))
  expect(near.open()).toBe(0)
  expect(screen.queryByText(/The microphone is open/)).toBeNull()
})

test.each([
  [
    'is hidden',
    () => {
      Object.defineProperty(document, 'visibilityState', { configurable: true, value: 'hidden' })
      fireEvent(document, new Event('visibilitychange'))
    },
  ],
  ['is left', () => void fireEvent(window, new Event('pagehide'))],
  ['goes away', () => cleanup()],
])('it closes when the page %s, and nothing is asked any more', async (_case, go) => {
  const near = microphone()
  const { asks } = open({ microphone: [yes] })
  await touch()
  await stop()
  go()
  expect([near.open(), near.closed()]).toEqual([0, 1])
  const before = asks()
  await new Promise((done) => setTimeout(done, 1_300))
  expect(asks()).toBe(before)
})

test('a page that is seen again goes on', async () => {
  const near = microphone()
  open({ microphone: [yes] })
  await touch()
  await stop()
  fireEvent(document, new Event('visibilitychange'))
  expect(near.open()).toBe(1)
})

test('a child who stops while the server is asked reads no reason, and nothing opens again', async () => {
  const near = microphone()
  const { asks } = open({ microphone: [yes, yes, yes, () => new Promise(() => undefined)] })
  await touch()
  await stop()
  await waitFor(() => expect(asks()).toBe(4), { timeout: 2_000 })
  await userEvent.click(await stop())
  near.speak(0.5)
  await quiet(400)
  expect(screen.queryByRole('alert')).toBeNull()
  expect(await tries()).toBeVisible()
})

test('a voice that was heard before the last yes stays heard', async () => {
  let answer = () => undefined as unknown
  const near = microphone()
  const slow = () =>
    new Promise<Response>((done) => {
      answer = () => done(Response.json({ allows: 'trying' }))
    })
  open({ microphone: [yes, yes, slow, yes] })
  near.speak(0.1)
  await touch()
  await screen.findByText('It works: the microphone hears you.')
  near.speak(0)
  await quiet(700)
  await act(async () => Promise.resolve(answer()))
  await quiet(50)
  expect(screen.getByText('It works: the microphone hears you.')).toBeVisible()
})

test('a child who is elsewhere on the page keeps their place', async () => {
  const near = microphone()
  const replies = [yes, yes, yes]
  open({ microphone: replies })
  await touch()
  await stop()
  const listen = screen.getByRole('button', { name: 'Listen' })
  listen.focus()
  replies.push(no)
  await waitFor(() => expect(near.open()).toBe(0), { timeout: 4_000 })
  await screen.findByText(TAKEN)
  expect(listen).toHaveFocus()
})

test('it closes alone after thirty seconds', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  const near = microphone()
  const { asks } = open({ microphone: [yes] })
  fireEvent.click(await tries())
  await stop()
  await act(() => vi.advanceTimersByTimeAsync(29_000))
  expect(near.open()).toBe(1)
  // Once each second.
  expect(asks()).toBeGreaterThan(25)
  expect(asks()).toBeLessThan(35)
  await act(() => vi.advanceTimersByTimeAsync(1_500))
  expect(near.open()).toBe(0)
  expect(await tries()).toBeVisible()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('a microphone that is unplugged is said', async () => {
  const near = microphone()
  open({ microphone: [yes] })
  await touch()
  await stop()
  act(near.unplug)
  expect(await screen.findByText(/No microphone works on this device/)).toBeVisible()
  expect(near.closed()).toBe(1)
})

test.each([
  ['the browser refuses', 'NotAllowedError', /Your browser keeps the microphone closed/],
  ['the page may not', 'SecurityError', /Your browser keeps the microphone closed/],
  ['there is none', 'NotFoundError', /No microphone works on this device/],
  ['another program has it', 'NotReadableError', /No microphone works on this device/],
  ['the address is not safe', undefined, /This browser cannot open a microphone here/],
])('the page says it when %s', async (_case, fault, why) => {
  noMicrophone(fault)
  open({ microphone: [yes] })
  await touch()
  expect(await screen.findByText(why)).toBeVisible()
  expect(await tries()).toBeVisible()
})

test('a child reads it in French', async () => {
  const near = microphone()
  open({ microphone: [yes], locale: 'fr' })
  await userEvent.click(await screen.findByRole('button', { name: 'Essayer le micro' }))
  await screen.findByText('Le micro est ouvert. Dis quelque chose.')
  near.speak(0.1)
  await screen.findByText('Ça marche : le micro t’entend.')
})
