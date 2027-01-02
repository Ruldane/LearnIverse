import { act, cleanup, fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { microphone, noMicrophone } from './fake-microphone'
import { open } from './lesson-page'
import { button, heard, OPEN, quiet, SAID, SAY, speak, touch, yes } from './say-it-page'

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

test('the last letter is not cut, and a page that goes away right after sends nothing', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  await touch(SAY)
  await screen.findByText(OPEN)
  near.speak(0.1)
  await quiet(250)
  await touch(SAID)
  expect([near.open(), near.recorded]).toEqual([1, ['began']])
  fireEvent(window, new Event('pagehide'))
  await quiet(400)
  expect(near.open()).toBe(0)
  expect(spoke()).toEqual([])
})

test('a noise before the last yes of the adult is not a voice', async () => {
  let agree = () => undefined as unknown
  const near = microphone()
  const later = () =>
    new Promise<Response>((done) => (agree = () => done(Response.json({ allows: 'answering' }))))
  const { spoke } = open({ microphone: [yes, yes, later, yes], spoken: [heard('first')] })
  await touch(SAY)
  await waitFor(() => expect(near.open()).toBe(1))
  near.speak(0.1)
  await quiet(250)
  near.speak(0)
  await quiet(150)
  agree()
  await screen.findByText(OPEN)
  await quiet(250)
  await touch(SAID)
  expect(await screen.findByText(/^I heard no sound\./)).toBeVisible()
  expect(spoke()).toEqual([])
})

test('a child who holds the button lets it go to end', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  const hold = await button(SAY)
  fireEvent.pointerDown(hold, { button: 0 })
  await screen.findByText(OPEN)
  near.speak(0.1)
  await quiet(500)
  expect(near.open()).toBe(1)
  expect(spoke()).toEqual([])
  fireEvent.pointerUp(hold)
  fireEvent.click(hold, { detail: 1 })
  expect(await screen.findByText('I heard:')).toBeVisible()
  expect(near.open()).toBe(0)
})

test('a short touch does not end, and a long one opens no menu', async () => {
  const near = microphone()
  open({ microphone: [yes] })
  const say = await button(SAY)
  fireEvent.pointerDown(say, { button: 0 })
  await waitFor(() => expect(near.recorded).toEqual(['began']), { interval: 5 })
  fireEvent.pointerUp(say)
  fireEvent.click(say, { detail: 1 })
  await quiet(350)
  expect(near.recorded).toEqual(['began'])
  // False: the browser was told not to.
  expect(fireEvent.contextMenu(say)).toBe(false)
})

test('with a key, one press begins and one press ends', async () => {
  const near = microphone()
  open({ microphone: [yes], spoken: [heard('first')] })
  const say = await button(SAY)
  say.focus()
  await userEvent.keyboard('{Enter}')
  await screen.findByText(OPEN)
  near.speak(0.1)
  await quiet(250)
  await userEvent.keyboard(' ')
  expect(await screen.findByText('I heard:')).toBeVisible()
  // The keyboard stays where it was: a key that is still down answers nothing.
  expect(say).toHaveFocus()
})

test('a finger that slid away and made no click does not take the next key', async () => {
  const near = microphone()
  open({ microphone: [yes], spoken: [heard('nothing'), heard('first')] })
  const say = await button(SAY)
  fireEvent.pointerDown(say, { button: 0 })
  await screen.findByText(OPEN)
  near.speak(0.1)
  await quiet(500)
  fireEvent.pointerUp(say)
  await screen.findByText(/^I did not understand an answer/)
  say.focus()
  await userEvent.keyboard('{Enter}')
  expect(await screen.findByText(OPEN)).toBeVisible()
})

test('a child who lets go while the browser asks is not cut: a touch ends it', async () => {
  let agree = () => undefined as unknown
  const near = microphone({ when: new Promise((done) => (agree = () => done(null))) })
  open({ microphone: [yes], spoken: [heard('first')] })
  const hold = await button(SAY)
  fireEvent.pointerDown(hold, { button: 0 })
  await screen.findByText(/Your browser can ask/)
  await quiet(500)
  fireEvent.pointerUp(hold)
  fireEvent.click(hold, { detail: 1 })
  agree()
  await screen.findByText(OPEN)
  near.speak(0.1)
  await quiet(250)
  await touch(SAID)
  expect(await screen.findByText('I heard:')).toBeVisible()
})

test('it ends alone after six seconds', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  fireEvent.click(await button(SAY))
  await screen.findByText(OPEN)
  near.speak(0.1)
  await act(() => vi.advanceTimersByTimeAsync(5_500))
  expect([near.open(), spoke().length]).toEqual([1, 0])
  await act(() => vi.advanceTimersByTimeAsync(1_000))
  expect(near.open()).toBe(0)
  expect(await screen.findByText('I heard:')).toBeVisible()
})

test('silence does not leave the page', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  await speak(near, 0)
  expect(await screen.findByText(/^I heard no sound\./)).toBeVisible()
  expect(spoke()).toEqual([])
  expect(near.open()).toBe(0)
})

test.each([
  ['the browser refuses', 'NotAllowedError', /Your browser keeps the microphone closed/],
  ['there is none', 'NotFoundError', /No microphone works on this device/],
  ['the address is not safe', undefined, /This browser cannot open a microphone here/],
])('the page says it when %s', async (_case, fault, why) => {
  noMicrophone(fault)
  open({ microphone: [yes] })
  await touch(SAY)
  expect(await screen.findByText(why)).toBeVisible()
  expect(await button(SAY)).toBeVisible()
})

test('a browser that cannot record says it, and closes the microphone', async () => {
  const near = microphone()
  vi.stubGlobal('MediaRecorder', undefined)
  open({ microphone: [yes] })
  await touch(SAY)
  expect(await screen.findByText(/This browser cannot open a microphone here/)).toBeVisible()
  expect(near.open()).toBe(0)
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
])('when the page %s, it closes and nothing is sent', async (_case, go) => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  await touch(SAY)
  await screen.findByText(OPEN)
  near.speak(0.1)
  await quiet(250)
  go()
  expect(near.open()).toBe(0)
  await quiet(400)
  expect(spoke()).toEqual([])
  expect(await button(SAY)).toBeVisible()
})

test('one microphone at a time: to say an answer ends the trial, and the trial ends the answer', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [heard('first')] })
  await touch('Try the microphone')
  await button('Stop the microphone')
  await touch(SAY)
  await screen.findByText(OPEN)
  expect(near.open()).toBe(1)
  gone('Stop the microphone')
  await touch('Try the microphone')
  await button('Stop the microphone')
  expect(near.open()).toBe(1)
  expect(await button(SAY)).toBeVisible()
  await quiet(400)
  expect(spoke()).toEqual([])
})

test('a trial that begins while an answer is understood drops the answer', async () => {
  const near = microphone()
  const { spoke } = open({ microphone: [yes], spoken: [() => new Promise(() => undefined)] })
  await speak(near)
  await screen.findByText('One moment…')
  await touch('Try the microphone')
  await button('Stop the microphone')
  expect(spoke()[0]?.dropped()).toBe(true)
  expect(screen.queryByText('One moment…')).toBeNull()
})

test('the lesson is not read aloud while the microphone is open', async () => {
  const near = microphone()
  const { said, dropped } = open({
    microphone: [yes],
    spoken: [heard('first')],
    speech: [() => new Promise(() => undefined)],
  })
  await touch('Listen')
  await waitFor(() => expect(said().length).toBeGreaterThan(0))
  await touch(SAY)
  await screen.findByText(OPEN)
  await waitFor(() => expect(dropped().every(Boolean)).toBe(true))
  const before = said().length
  const listen = await button('Listen')
  expect(listen).toHaveAttribute('aria-disabled', 'true')
  await userEvent.click(listen)
  expect(said()).toHaveLength(before)
  near.speak(0.1)
  await quiet(250)
  await touch(SAID)
  await screen.findByText('I heard:')
  expect(listen).toHaveAttribute('aria-disabled', 'false')
  await userEvent.click(listen)
  await waitFor(() => expect(said().length).toBeGreaterThan(before))
})
