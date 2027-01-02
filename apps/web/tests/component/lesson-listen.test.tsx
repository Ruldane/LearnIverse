import { act, cleanup, fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { device, voice } from './device-voice'
import { player } from './our-voice'
import { at, chose, confirm, open, pick, question, says } from './lesson-page'

const EN = voice('en-GB')
const FR = voice('fr-FR')
const listen = async () => userEvent.click(await screen.findByRole('button', { name: 'Listen' }))
const marked = () => [...document.querySelectorAll('[data-saying]')].map((one) => one.textContent)
const ready = () => screen.findByText('Compare 1/3 and 1/6.')

afterEach(() => {
  // The page goes before its device: leaving is silence.
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

test.each(['mat', 'harbour', 'workshop'])(
  'reads what is written, in its order, and marks it (%s)',
  async (world) => {
    const { said, begins, ends, finish, synthesis } = device(EN)
    const { sent } = open({ world: [says({ world })] })
    await ready()
    // Never without a touch.
    expect(synthesis.speak).not.toHaveBeenCalled()
    await listen()
    expect(marked()).toEqual([])
    begins()
    expect(marked()).toEqual(['Compare 1/3 and 1/6.'])
    ends()
    begins()
    expect(marked()).toEqual(['1/3 of the first strip'])
    finish()
    expect(said).toEqual(
      [
        'Compare one third and one sixth.',
        'one third of the first strip',
        'one sixth of the second strip',
        'I don’t know',
      ].map((text) => [text, 'en-GB']),
    )
    expect(marked()).toEqual([])
    expect(screen.getByRole('button', { name: 'Listen' })).toBeVisible()
    expect(screen.queryByRole('alert')).toBeNull()
    // Nobody is told.
    expect(sent('view_choose')).toEqual([])
  },
)

test('the words of an accepted lesson are read in their own language', async () => {
  const words = {
    objective: 'Tu compares 1/3 et 1/6.',
    explanations: ['Une part est plus grande.'],
    example: { first: 2, second: 10, longer: 'first' },
    language: 'fr',
    by_ai: true,
  }
  const get = () => [says({ session: at(1, null, question(3, 6), undefined, 'none', words) })]
  const both = device(EN, FR)
  const first = open({ get: get() })
  await listen()
  both.finish()
  expect(both.said.slice(0, 2)).toEqual([
    ['Tu compares un tiers et un sixième.', 'fr-FR'],
    ['Une part est plus grande.', 'fr-FR'],
  ])
  expect(both.said.at(-1)).toEqual(['one half of the first strip is the longer piece.', 'en-GB'])
  expect(first.said()).toEqual([])
  first.leave()

  // Each passage has the voice that it can have, in its order.
  const one = device(EN)
  const ours = player()
  const second = open({ get: get() })
  await listen()
  await ours.begins()
  expect(second.said()).toEqual(
    ['Tu compares un tiers et un sixième.', 'Une part est plus grande.'].map((text) => ({
      text,
      language: 'fr',
    })),
  )
  expect(one.said).toEqual([])
  ours.ends()
  await ours.begins()
  ours.ends()
  one.finish()
  expect(one.texts().at(-1)).toBe('one half of the first strip is the longer piece.')
  expect(one.texts()).not.toContain('Une part est plus grande.')
})

test.each(['get', 'world', 'view'] as const)(
  'the button waits for the lesson: "Checking…" is not what a child wants to hear (%s)',
  async (late) => {
    device(EN)
    let arrive: (said: Response) => void = () => undefined
    open({ [late]: [() => new Promise<Response>((done) => (arrive = done))] })
    await screen.findByText('Checking…')
    // The rest has arrived.
    await screen.findByRole('heading', { name: 'Compare two pieces' })
    await act(() => new Promise((done) => setTimeout(done, 50)))
    expect(screen.queryByRole('button', { name: 'Listen' })).toBeNull()
    const replies = {
      get: { session: at(1, null, question(3, 6)) },
      world: { world: null },
      view: { letters: 'usual', one_at_a_time: false },
    }
    arrive(Response.json(replies[late]))
    expect(await screen.findByRole('button', { name: 'Listen' })).toBeVisible()
  },
)

test('a lesson that cannot be shown says so aloud', async () => {
  const { finish, texts } = device(EN)
  open({ get: [says({}, 500)] })
  await listen()
  finish()
  expect(texts()[0]).toBe('Your lesson cannot be shown.')
})

test('a remote voice is never used, even when the browser prefers it', async () => {
  const remote = voice('en-US', { name: 'far', localService: false, default: true })
  const { said, arrives } = device(remote)
  open({})
  await ready()
  // The list of a browser often arrives after the page.
  arrives(remote, voice('en-AU'), voice('en_GB', { name: 'near', default: true }))
  await listen()
  expect(said).toEqual([['Compare one third and one sixth.', 'near']])
})

test('"Stop" is silence, and "Listen" starts again from the top', async () => {
  const { begins, ends, endsLate, synthesis, texts } = device(EN)
  open({})
  await listen()
  begins()
  ends()
  begins()
  await userEvent.click(screen.getByRole('button', { name: 'Stop' }))
  expect(synthesis.cancel).toHaveBeenCalled()
  expect(marked()).toEqual([])
  endsLate()
  expect(texts()).toHaveLength(2)
  expect(screen.queryByRole('alert')).toBeNull()
  await listen()
  expect(texts()[2]).toBe(texts()[0])
})

test('an answer is silence: the words are no longer there', async () => {
  const { begins, synthesis, texts } = device(EN)
  const after = at(2, 'independent_correct', question(8, 4))
  open({ submit: [says(after)] })
  await listen()
  begins()
  await pick(/first strip/)
  // To choose a piece changes nothing of what is read.
  expect(synthesis.cancel).not.toHaveBeenCalled()
  await confirm()
  await screen.findByText('Yes, that’s it.')
  await vi.waitFor(() => expect(synthesis.cancel).toHaveBeenCalled())
  expect(texts()).toHaveLength(1)
  expect(screen.getByRole('button', { name: 'Listen' })).toBeVisible()
})

test('a piece that is taken does not cut the voice', async () => {
  const { begins, synthesis } = device(EN)
  open({ world: [says({ world: 'harbour' })] })
  await listen()
  begins()
  await userEvent.click(screen.getByRole('button', { name: /first strip/ }))
  // The page changed, and what is read did not.
  expect(await screen.findByText('In your hands')).toBeVisible()
  expect(synthesis.cancel).not.toHaveBeenCalled()
  expect(screen.getByRole('button', { name: 'Stop' })).toBeVisible()
})

test('leaving is silence', async () => {
  const { begins, synthesis } = device(EN)
  const { leave } = open({})
  await listen()
  begins()
  fireEvent(window, new Event('pagehide'))
  expect(synthesis.cancel).toHaveBeenCalledTimes(1)
  await listen()
  begins()
  leave()
  expect(synthesis.cancel).toHaveBeenCalledTimes(2)
})

test.each(['ends', 'fails'] as const)(
  'a voice that says nothing is not taken for a voice that spoke: ours reads (%s)',
  async (how) => {
    const heard = device(EN)
    const ours = player()
    const { said } = open({})
    await listen()
    heard[how]()
    await ours.begins()
    expect(marked()).toEqual(['Compare 1/3 and 1/6.'])
    ours.ends()
    await ours.begins()
    // It is not tried again for each passage.
    expect(heard.texts()).toHaveLength(1)
    expect(said().map(({ text }) => text)).toEqual([
      'Compare one third and one sixth.',
      'one third of the first strip',
      'one sixth of the second strip',
    ])
    expect(screen.queryByRole('alert')).toBeNull()
    // The next time it has its chance.
    await userEvent.click(screen.getByRole('button', { name: 'Stop' }))
    await listen()
    expect(heard.texts()).toHaveLength(2)
  },
)

test('a voice that never starts is given up, and it cannot come back in the middle', async () => {
  const { synthesis, endsLate } = device(EN)
  player()
  const { said } = open({})
  const button = await screen.findByRole('button', { name: 'Listen' })
  vi.useFakeTimers()
  fireEvent.click(button)
  act(() => void vi.advanceTimersByTime(4_000))
  expect(said()).toEqual([])
  act(() => void vi.advanceTimersByTime(2_000))
  expect(said()).toHaveLength(1)
  expect(synthesis.cancel).toHaveBeenCalled()
  endsLate()
  expect(said()).toHaveLength(1)
  expect(screen.queryByRole('alert')).toBeNull()
})

test('a voice that started has all its time', async () => {
  const { begins } = device(EN)
  open({})
  const button = await screen.findByRole('button', { name: 'Listen' })
  vi.useFakeTimers()
  fireEvent.click(button)
  begins()
  act(() => void vi.advanceTimersByTime(60_000))
  expect(screen.queryByRole('alert')).toBeNull()
})

test('one thing at a time: what is put away is not read', async () => {
  const { finish, texts } = device(EN)
  open({
    world: [says({ world: 'harbour' })],
    view: [says({ letters: 'usual', one_at_a_time: true })],
  })
  await listen()
  finish()
  expect(texts()).toEqual(['Step 1 of 2', 'Compare one third and one sixth.'])
  await userEvent.click(screen.getByRole('button', { name: 'Go on' }))
  await listen()
  finish()
  expect(texts().slice(3)).toEqual([
    'Compare one third and one sixth.',
    'one third of the first strip',
    'one sixth of the second strip',
  ])
})

test('the help is read, with the tip of the teacher', async () => {
  const { finish, texts } = device(EN)
  const helped = at(2, 'incorrect', question(3, 6, 'strips'))
  open({ get: [says({ session: helped })], teachers: [chose('Lina')] })
  await screen.findByText('Lina says where to look.', { exact: false })
  await listen()
  finish()
  expect(texts().join(' ')).toMatch(/Lina says where to look.*cut into 3 equal parts/)
})

test('the ways to explain a choice are read, each one', async () => {
  const { finish, texts } = device(EN)
  const wrong = at(2, 'incorrect', question(3, 6, 'strips'), undefined, 'waiting')
  open({ get: [says({ session: wrong })] })
  await listen()
  finish()
  expect(texts()).toContain('I guessed')
  expect(texts().length).toBeGreaterThanOrEqual(7)
})

test('in French too', async () => {
  const { finish, said } = device(EN, FR)
  open({ locale: 'fr' })
  await userEvent.click(await screen.findByRole('button', { name: 'Écouter' }))
  finish()
  expect(said).toContainEqual(['un tiers de la première bande', 'fr-FR'])
})
