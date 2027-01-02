import { act, cleanup, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { microphone } from './fake-microphone'
import { cut, says } from './lesson-page'
import { heard, only, quiet, yes } from './say-it-page'
import { button, open, passages, touch } from './studio-page'

const SAY = 'Hold and say your line'
const SAID = 'I have said it'
const YES = 'Yes, this is my line'
const OPEN = 'The microphone is open. Say one of the three lines.'

Element.prototype.setPointerCapture = () => undefined

async function speak(near: ReturnType<typeof microphone>, strength = 0.1) {
  await touch(SAY)
  await screen.findByText(OPEN)
  near.speak(strength)
  await quiet(250)
  await touch(SAID)
}

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  Reflect.deleteProperty(navigator, 'mediaDevices')
})

test.each([
  ['nobody allowed it', says({ allows: 'nothing' })],
  ['an adult allowed something else', only],
  ['nobody knows', cut],
])('nobody is asked to speak when %s', async (_case, reply) => {
  microphone()
  open({ microphone: [reply] })
  await touch('Ask for a book')
  await quiet(20)
  expect(screen.queryByRole('button', { name: SAY })).toBeNull()
  expect(await button('Line 1A.')).toBeVisible()
})

test('a child says a line, reads what was understood, and it is played after their yes', async () => {
  const near = microphone()
  const page = open({ microphone: [yes], line: [heard('second')] })
  await touch('Ask for a book')
  await speak(near)
  expect(await screen.findByText('I heard:')).toHaveTextContent('I heard: Line 1B.')
  expect((await passages())[0]).not.toContain('Line 1B.')
  expect(page.spoke().map(({ address, method }) => [address, method])).toEqual([
    ['/api/v1/microphone/line?language=en&scene=library&turn=1', 'POST'],
  ])
  await touch(YES)
  expect(screen.getByText('Reply 1B.', { selector: '.bubble' })).toHaveFocus()
  expect((await passages())[0]).toContain('Line 1B.')
  expect([near.open(), near.closed()]).toEqual([0, 1])
})

test.each([
  ['first', 'Line 2A.'],
  ['third', 'Line 2C.'],
])('in another passage, the %s line', async (said, text) => {
  const near = microphone()
  const page = open({ microphone: [yes], line: [heard(said)] })
  await touch('Ask to join a game')
  await touch('Line 1A.')
  await touch('Go on')
  await speak(near)
  expect(await screen.findByText('I heard:')).toHaveTextContent(text)
  expect(page.spoke()[0]?.address).toBe('/api/v1/microphone/line?language=en&scene=game&turn=2')
})

test('something else is not understood, and it is no mistake', async () => {
  const near = microphone()
  open({ microphone: [yes], line: [heard('nothing'), heard('unsure')] })
  await touch('Ask for a book')
  await speak(near)
  expect(await screen.findByText(/I did not recognise one of the three lines/)).toBeVisible()
  expect(screen.getByText(/it is not a mistake/)).toBeVisible()
  // What an answer of the lesson gives means nothing here.
  await speak(near)
  expect(await screen.findByText(/This does not work right now/)).toBeVisible()
  expect(await button('Line 1A.')).toBeVisible()
})

test('a line that is touched while it is understood wins', async () => {
  const near = microphone()
  let arrive: (answer: Response) => void = () => undefined
  const late = new Promise<Response>((arrives) => void (arrive = arrives))
  open({ microphone: [yes], line: [() => late] })
  await touch('Ask for a book')
  await speak(near)
  await touch('Line 1C.')
  await act(async () => {
    arrive(Response.json({ heard: 'first' }))
    await late
  })
  await quiet(20)
  expect(screen.queryByText('I heard:')).toBeNull()
  await touch('Go on')
  expect(screen.queryByText('I heard:')).toBeNull()
  expect((await passages())[0]).toContain('Line 1C.')
})

test('an adult takes it back, and every line can still be touched', async () => {
  const near = microphone()
  open({
    microphone: [yes],
    line: [says({ code: 'microphone_closed' }, 403)],
  })
  await touch('Ask for a book')
  await speak(near)
  expect(
    await screen.findByText('An adult closed the microphone. You can do everything without it.'),
  ).toBeVisible()
  await touch('Line 1A.')
  expect(screen.getByText('Reply 1A.', { selector: '.bubble' })).toBeVisible()
})

test('a line can take ten seconds, and no more', async () => {
  const near = microphone({ lasts: 15 })
  const { spoke } = open({ microphone: [yes], line: [heard('first')] })
  await touch('Ask for a book')
  await speak(near)
  await screen.findByText('I heard:')
  const sound = spoke()[0]?.body as ArrayBuffer
  expect(sound.byteLength).toBe(11 * 32_000)
})

test('the microphone closes alone after ten seconds', async () => {
  const near = microphone()
  open({ microphone: [yes], line: [heard('first')] })
  await touch('Ask for a book')
  const say = await button(SAY)
  vi.useFakeTimers()
  say.click()
  await act(() => vi.advanceTimersByTimeAsync(9_500))
  expect(near.open()).toBe(1)
  await act(() => vi.advanceTimersByTimeAsync(1_500))
  expect(near.open()).toBe(0)
  vi.useRealTimers()
  await waitFor(() => expect(near.closed()).toBe(1))
})

test('the voice is silent while the microphone is open', async () => {
  microphone()
  open({ microphone: [yes] })
  await touch('Ask for a book')
  await touch(SAY)
  await screen.findByText(OPEN)
  expect(await button('Listen')).toHaveAttribute('aria-disabled', 'true')
  await touch('Another conversation')
  await waitFor(async () =>
    expect(await button('Listen')).toHaveAttribute('aria-disabled', 'false'),
  )
})

test('the microphone can be tried in the place of waiting', async () => {
  const near = microphone()
  open({ microphone: [yes], line: [() => new Promise<Response>(() => undefined)] })
  await touch('Ask for a book')
  await speak(near)
  expect(await screen.findByText('One moment…')).toBeVisible()
  await touch('Try the microphone')
  await waitFor(() => expect(screen.queryByText('One moment…')).toBeNull())
})

test('in French, the lines in French are listened for', async () => {
  const near = microphone()
  const page = open({ microphone: [yes], line: [heard('third')] }, 'fr')
  await touch('Ask for a book')
  await touch('Maintiens et dis ta réplique')
  await screen.findByText('Le micro est ouvert. Dis une des trois répliques.')
  near.speak(0.1)
  await quiet(250)
  await touch('J’ai fini')
  expect(await screen.findByText(/^J’ai entendu/)).toHaveTextContent('Line 1C.')
  const asked = page.calls.map(({ address }) => address)
  expect(asked).toContain('/api/v1/studio/scenes?language=fr')
  expect(asked).toContain('/api/v1/microphone/line?language=fr&scene=library&turn=1')
})
