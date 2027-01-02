import { cleanup, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'

import { cut, says } from './lesson-page'
import { button, open, passages, playAll, scene, score, SCENES, touch } from './studio-page'

const VIEW = { letters: 'usual', one_at_a_time: true }
const gone = (name: string | RegExp) => expect(screen.queryByRole('button', { name })).toBeNull()

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

test('three conversations, each with its goal, and nobody is marked', async () => {
  const { calls } = open()
  for (const { title, goal, plays } of SCENES) {
    const poster = await button(title)
    expect(poster).toHaveAccessibleDescription(`${goal} ${plays}`)
  }
  expect(screen.getByText(/No line is wrong, nobody marks you, and nothing is kept/)).toBeVisible()
  expect(calls.map(({ address }) => address)).toContain('/api/v1/studio/scenes?language=en')
  // The page takes the keyboard from nobody when it opens.
  expect(document.body).toHaveFocus()
})

test('a child plays a conversation to its end, without a microphone', async () => {
  const { calls } = open()
  await touch('Ask for a book')
  const puppet = await screen.findByText('The puppet says 1.', { selector: '.bubble' })
  expect(puppet).toHaveFocus()
  expect(screen.getByText('Your goal: library.', { selector: '.stage p' })).toBeVisible()
  gone('Go on')
  await touch('Line 1B.')
  const reply = screen.getByText('Reply 1B.', { selector: '.bubble' })
  expect(reply).toHaveFocus()
  const stage = screen.getByRole('region', { name: 'Your line' })
  expect(stage).toHaveTextContent('Line 1B.')
  expect(stage).toHaveTextContent('Note 1B.')
  gone('Line 1A.')
  await touch('Go on')
  expect(screen.getByText('The puppet says 2.', { selector: '.bubble' })).toHaveFocus()
  await touch('Line 2A.')
  await touch('Go on')
  await touch('Line 3C.')
  gone('Go on')
  await touch('To the end')
  expect(screen.getByText(/The curtain falls/)).toHaveFocus()
  expect(await passages()).toEqual([
    expect.stringMatching(/says 1\..*Line 1B\..*Reply 1B\..*Note 1B\./),
    expect.stringMatching(/says 2\..*Line 2A\..*Reply 2A\..*Note 2A\./),
    expect.stringMatching(/says 3\..*Line 3C\..*Reply 3C\..*Note 3C\./),
  ])
  // Nothing of it went anywhere.
  expect(
    calls.filter(({ method, address }) => method !== 'GET' && !address.endsWith('_get')),
  ).toEqual([])
})

test('what was said, what is asked now, and what is still to come', async () => {
  open()
  await touch('Ask for a book')
  await touch('Line 1A.')
  await touch('Go on')
  const places = within(await score()).getAllByRole('listitem')
  expect(places.map((place) => place.getAttribute('aria-current'))).toEqual([null, 'step', null])
  const [first, second, third] = await passages()
  expect(first).toContain('Line 1A.')
  expect(second).toContain('The puppet says 2.')
  expect(second).toContain('It is your turn')
  expect(third).toContain('Still to come')
  // It is not told before its time.
  expect(third).not.toContain('The puppet says 3.')
})

test('a line can be said another way at once', async () => {
  open()
  await touch('Ask for a book')
  await touch('Line 1A.')
  await touch('Say it another way')
  expect(screen.getByText('The puppet says 1.', { selector: '.bubble' })).toHaveFocus()
  expect((await passages())[0]).not.toContain('Line 1A.')
  await touch('Line 1C.')
  expect(screen.getByText('Reply 1C.', { selector: '.bubble' })).toBeVisible()
})

test('only the difficult passage is played again', async () => {
  open()
  await playAll('1A', '2A', '3A')
  await touch('Play passage 2 again')
  expect(screen.getByText('The puppet says 2.', { selector: '.bubble' })).toHaveFocus()
  expect(await passages()).toEqual([
    expect.stringContaining('Line 1A.'),
    expect.not.stringContaining('Line 2A.'),
    expect.stringContaining('Line 3A.'),
  ])
  gone(/^Play passage/)
  await touch('Line 2C.')
  // The others are still there: nothing else is asked.
  await touch('To the end')
  expect(screen.getByText(/^The curtain falls/)).toHaveFocus()
  expect(await passages()).toEqual([
    expect.stringContaining('Line 1A.'),
    expect.stringContaining('Line 2C.'),
    expect.stringContaining('Line 3A.'),
  ])
})

test('from the beginning, or another conversation', async () => {
  open()
  await playAll('1A', '2A', '3A')
  await touch('From the beginning')
  expect(screen.getByText('The puppet says 1.', { selector: '.bubble' })).toHaveFocus()
  expect((await passages()).join()).not.toContain('Line')
  await touch('Line 1B.')
  await touch('Another conversation')
  expect(screen.getByRole('heading', { name: /Which conversation/ })).toHaveFocus()
  await touch('Ask to join a game')
  expect((await passages()).join()).not.toContain('Line')
  expect(screen.getByText('Your goal: game.', { selector: '.stage p' })).toBeVisible()
})

test('all of it with the keyboard', async () => {
  open()
  ;(await button('Ask for a book')).focus()
  await userEvent.keyboard('{Enter}')
  await userEvent.tab()
  expect(await button('Line 1A.')).toHaveFocus()
  await userEvent.tab()
  await userEvent.keyboard('{Enter}')
  expect(screen.getByText('Reply 1B.', { selector: '.bubble' })).toHaveFocus()
  await userEvent.tab()
  expect(await button('Go on')).toHaveFocus()
})

test('one thing at a time: the conversation is written under the stage at the end', async () => {
  open({ view: says(VIEW) })
  await button('Ask for a book')
  await screen.findByRole('button', { name: 'One thing at a time', pressed: true })
  await touch('Ask for a book')
  expect(screen.queryByRole('region', { name: 'The conversation' })).toBeNull()
  for (const name of ['1A', '2A', '3A']) {
    await touch(`Line ${name}.`)
    await touch(name === '3A' ? 'To the end' : 'Go on')
  }
  expect((await passages()).join()).toContain('Line 1A.')
})

test.each([
  ['the server is down', cut],
  ['nobody is signed in', says({ code: 'not_signed_in' }, 401)],
  ['there is none', says([])],
  ['one has no line', says([{ ...scene('game', 'X'), turns: [{ says: 'Hello', lines: [] }] }])],
  ['one has no end', says([{ ...scene('game', 'X'), turns: [] }])],
  ['something else comes', says({ scenes: SCENES })],
])('the conversations cannot be read when %s', async (_case, reply) => {
  open({ scenes: [reply] })
  expect(await screen.findByText(/The conversations cannot be read now/)).toBeVisible()
  expect(screen.queryByRole('heading', { name: /Which conversation/ })).toBeNull()
  // Somebody to talk to does not depend on it.
  expect(screen.getByRole('link', { name: 'Talk to someone' })).toBeVisible()
})

test('two role cards, with a place for other words', async () => {
  const print = vi.fn()
  vi.stubGlobal('print', print)
  const { container } = open()
  await touch('Ask for a book')
  await touch('Print the role cards')
  expect(print).toHaveBeenCalledOnce()
  const [puppet, child, ...more] = container.querySelectorAll('.role-cards article')
  expect(more).toEqual([])
  for (const number of [1, 2, 3]) {
    expect(puppet).toHaveTextContent(`The puppet says ${number}.`)
    for (const letter of ['A', 'B', 'C']) {
      // The same letter on both cards: who plays the puppet finds what to answer.
      expect(puppet).toHaveTextContent(`${letter} Reply ${number}${letter}.`)
      expect(child).toHaveTextContent(`${letter} Line ${number}${letter}.`)
    }
  }
  expect(child?.textContent.match(/In my own words/g)).toHaveLength(3)
  // What is only for paper is not read twice by a screen reader.
  expect(container.querySelector('.role-cards')).toHaveAttribute('aria-hidden', 'true')
})

test('the voice reads the stage, and not the whole conversation again', async () => {
  const { container } = open()
  await touch('Ask for a book')
  await touch('Line 1A.')
  const read = [...container.querySelectorAll('[data-aloud]')].map(({ textContent }) => textContent)
  expect(read).toEqual(['Reply 1A.', 'Line 1A.', 'Note 1A.'])
  expect(await button('Listen')).toBeVisible()
})
