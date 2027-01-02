import { cleanup, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { microphone } from './fake-microphone'
import { at, cut, open, question, says, type Reply } from './lesson-page'
import {
  button,
  heard,
  NEXT,
  only,
  OPEN,
  quiet,
  SAID,
  SAY,
  speak,
  touch,
  YES,
  yes,
} from './say-it-page'

const gone = (name: string) => expect(screen.queryByRole('button', { name })).toBeNull()

// The events of these tests have no finger behind them: there is none to keep.
Element.prototype.setPointerCapture = () => undefined

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  Reflect.deleteProperty(navigator, 'mediaDevices')
  Reflect.deleteProperty(document, 'visibilityState')
})

test.each<[string, Reply]>([
  ['nobody allowed it', says({ allows: 'nothing' })],
  ['an adult allowed something else', only],
  ['nobody knows', cut],
  ['something strange is allowed', says({ allows: 'everything' })],
])('nobody is asked to speak when %s', async (_case, reply) => {
  const near = microphone()
  const { asks } = open({ microphone: [reply] })
  await screen.findByText('Compare 1/3 and 1/6.')
  await waitFor(() => expect(asks()).toBe(1))
  await quiet(20)
  gone(SAY)
  expect(near.asked).toEqual([])
})

test('a child says an answer, reads what was understood, and says yes', async () => {
  const near = microphone()
  const page = open({ microphone: [yes], spoken: [heard('first')], submit: [NEXT] })
  await speak(near)
  const understood = await screen.findByText('I heard:')
  expect(understood).toHaveTextContent('I heard: 1/3 of the first strip')
  // The lesson knows nothing yet, and nothing was chosen in the place of the child.
  expect(page.sent('attempt_submit')).toEqual([])
  expect(screen.getAllByRole('radio').filter((one) => (one as HTMLInputElement).checked)).toEqual(
    [],
  )
  const [spoke, ...more] = page.spoke()
  expect(more).toEqual([])
  expect(spoke?.address).toBe('/api/v1/microphone/answer?language=en&first=3&second=6')
  await touch(YES)
  await waitFor(() => expect(page.sent('attempt_submit')).toHaveLength(1))
  // An answer like any other: nothing says that it was spoken.
  expect(Object.keys(page.sent('attempt_submit')[0] ?? {}).sort()).toEqual(
    ['answer', 'request_id', 'locale', 'session_id', 'turn'].sort(),
  )
  expect(page.sent('attempt_submit')[0]).toMatchObject({ answer: 'first', turn: 1 })
  expect([near.open(), near.closed()]).toEqual([0, 1])
})

test('what leaves the page is a plain sound, of six seconds at most', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  await speak(near)
  await screen.findByText('I heard:')
  const sound = new DataView(spoke()[0]?.sound ?? new ArrayBuffer(0))
  // 16,000 numbers a second, of two bytes, the small one first. Too loud stays the loudest.
  expect(sound.byteLength).toBe((16_000 + 4) * 2)
  expect([0, 2, 4, 6].map((place) => sound.getInt16(place, true))).toEqual([
    0, 16384, -32767, 32767,
  ])
  expect(near.recorded).toEqual(['began', 'ended'])
})

test.each([
  ['second', 'I heard: 1/6 of the second strip', 'second'],
  ['unsure', 'I heard: I don’t know', 'unsure'],
])('the answer %s', async (understood, text, answer) => {
  const near = microphone()
  const { sent } = open({ microphone: [yes], spoken: [heard(understood)], submit: [NEXT] })
  await speak(near)
  expect(await screen.findByText('I heard:')).toHaveTextContent(text)
  await touch(YES)
  await waitFor(() => expect(sent('attempt_submit')[0]).toMatchObject({ answer }))
})

test('a child says no, and speaks again', async () => {
  const near = microphone()
  const { sent } = open({ microphone: [yes], spoken: [heard('second'), heard('first')] })
  await speak(near)
  await touch('No')
  expect(screen.queryByText('I heard:')).toBeNull()
  expect(await screen.findByText('Say it again, or touch your answer.')).toBeVisible()
  expect(await button(SAY)).toHaveFocus()
  await speak(near)
  expect(await screen.findByText('I heard:')).toHaveTextContent('first strip')
  expect(sent('attempt_submit')).toEqual([])
})

test('two touches of yes are one answer', async () => {
  const near = microphone()
  const { sent } = open({
    microphone: [yes],
    spoken: [heard('first')],
    submit: [() => new Promise(() => undefined)],
  })
  await speak(near)
  await userEvent.dblClick(await button(YES))
  expect(sent('attempt_submit')).toHaveLength(1)
  expect(await button(YES)).toHaveAttribute('aria-disabled', 'true')
})

test('a browser that gives a longer sound sends seven seconds of it', async () => {
  const near = microphone({ lasts: 9 })
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  await speak(near)
  await screen.findByText('I heard:')
  expect(spoke()[0]?.sound.byteLength).toBe(7 * 16_000 * 2)
})

test('something else is not an answer, and the page never says what it believed to hear', async () => {
  const near = microphone()
  open({ microphone: [yes], spoken: [heard('nothing')] })
  await speak(near)
  expect(await screen.findByText(/^I did not understand an answer\./)).toBeVisible()
  gone(YES)
  expect(await button(SAY)).toBeVisible()
  expect(screen.getByRole('radiogroup')).toBeVisible()
})

test('nothing is recorded before the last yes of the adult', async () => {
  const near = microphone()
  open({ microphone: [yes, yes, only] })
  await touch(SAY)
  expect(await screen.findByText(/^An adult closed the microphone/)).toBeVisible()
  expect(near.recorded).toEqual([])
  expect(near.open()).toBe(0)
  gone(SAY)
})

test('an adult takes it back while the child speaks: nothing leaves the page', async () => {
  const near = microphone()
  const replies = [yes, yes, yes]
  const { spoke } = open({ microphone: replies, spoken: [heard('first')] })
  await touch(SAY)
  await screen.findByText(OPEN)
  near.speak(0.1)
  replies.push(only)
  expect(
    await screen.findByText(/^An adult closed the microphone/, {}, { timeout: 2_500 }),
  ).toHaveFocus()
  expect([near.open(), spoke().length]).toEqual([0, 0])
  gone(SAY)
  // What is still allowed is still there.
  expect(await button('Try the microphone')).toBeVisible()
})

test('an adult takes it back while the sound is understood: the answer is thrown away', async () => {
  const near = microphone()
  const { sent } = open({
    microphone: [yes, yes, yes, says({ allows: 'nothing' })],
    spoken: [says({ code: 'microphone_closed' }, 403)],
  })
  await speak(near)
  expect(await screen.findByText(/^An adult closed the microphone/)).toBeVisible()
  expect(screen.queryByText('I heard:')).toBeNull()
  gone(SAY)
  expect(sent('attempt_submit')).toEqual([])
})

test.each<[string, Reply]>([
  ['the network is cut', cut],
  ['the listener is down', says({ code: 'unavailable' }, 503)],
  ['the answer is strange', says({ heard: 'a secret of a child' })],
  ['the answer is empty', says(null)],
])('the page says it when %s, and the pieces can be touched', async (_case, reply) => {
  const near = microphone()
  open({ microphone: [yes], spoken: [reply, heard('first')] })
  await speak(near)
  expect(await screen.findByText(/^This does not work right now\./)).toBeVisible()
  expect(document.body).not.toHaveTextContent('secret')
  expect(screen.getByRole('radiogroup')).toBeVisible()
  await speak(near)
  expect(await screen.findByText('I heard:')).toBeVisible()
})

test('a sound that the browser cannot read again is said', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes] })
  await touch(SAY)
  await screen.findByText(OPEN)
  near.speak(0.1)
  await quiet(250)
  vi.stubGlobal('OfflineAudioContext', undefined)
  await touch(SAID)
  expect(await screen.findByText(/^This does not work right now\./)).toBeVisible()
  expect(spoke()).toEqual([])
})

test.each([
  ['answers with a touch', async () => userEvent.click(await button('This is my answer'))],
  ['leaves', async () => Promise.resolve(cleanup())],
])('nothing of it stays when the child %s meanwhile', async (_case, go) => {
  const near = microphone()
  const { spoke } = open({
    microphone: [yes],
    spoken: [() => new Promise(() => undefined)],
    submit: [NEXT],
  })
  await userEvent.click(await screen.findByRole('radio', { name: /first strip/ }))
  await speak(near)
  await waitFor(() => expect(spoke()).toHaveLength(1))
  expect(spoke()[0]?.dropped()).toBe(false)
  await go()
  await waitFor(() => expect(spoke()[0]?.dropped()).toBe(true))
  expect(screen.queryByText('I heard:')).toBeNull()
})

test.each(['harbour', 'workshop'])('it is the same in the place %s', async (world) => {
  const near = microphone()
  const { sent } = open({
    microphone: [yes],
    spoken: [heard('second')],
    submit: [NEXT],
    world: [says({ world })],
    get: [says({ session: at(1, null, question(2, 5, 'none', 'pizzas')) })],
  })
  await speak(near)
  expect(await screen.findByText('I heard:')).toHaveTextContent('Second pizza, 5 friends')
  await touch(YES)
  await waitFor(() => expect(sent('attempt_submit')[0]).toMatchObject({ answer: 'second' }))
})

test('the page says what it understands, and where somebody can be talked to', async () => {
  microphone()
  open({ microphone: [yes] })
  const place = within(await screen.findByRole('region', { name: 'Say your answer' }))
  expect(place.getByText(/The computer only understands the answers/)).toBeVisible()
  expect(place.getByText(/a person is there for that/)).toBeVisible()
})

test('a child reads it in French', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')], locale: 'fr' })
  await touch('Maintiens et dis ta réponse')
  await screen.findByText('Le micro est ouvert. Dis ta réponse.')
  near.speak(0.1)
  await quiet(250)
  await touch('J’ai fini')
  expect(await screen.findByText('J’ai entendu :')).toHaveTextContent('1/3 de la première bande')
  expect(spoke()[0]?.address).toContain('language=fr')
})

test('what was understood belongs to the question as it was: a help starts from nothing', async () => {
  const near = microphone()
  const { sent } = open({
    microphone: [yes],
    spoken: [heard('first')],
    help: [says(at(1, null, question(3, 6, 'strips', 'strips', true)))],
  })
  await speak(near)
  await screen.findByText('I heard:')
  await touch('Help me first')
  await waitFor(() => expect(screen.queryByText('I heard:')).toBeNull())
  expect(await button(SAY)).toBeVisible()
  expect(sent('attempt_submit')).toEqual([])
})
