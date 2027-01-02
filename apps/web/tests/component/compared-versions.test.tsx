import { within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'

import { ADDRESS, gives } from './given-addresses'
import { document as kept, drawing, LEO } from './pages-from-school'
import { holds, items, open, TWO, words } from './versions-of-a-page'

beforeEach(() => {
  drawing()
})

test('says which lines came and which went, only when somebody asks', async () => {
  const { sent } = await open(TWO)
  const [newer, older] = await items(2)
  expect(sent(`GET ${LEO}/a/content`)).toEqual([])
  expect(within(older as HTMLElement).queryByRole('button', { name: /^What changed/ })).toBeNull()
  const button = within(newer).getByRole('button', { name: /^What changed/ })
  expect(button).toHaveAttribute('aria-expanded', 'false')
  await userEvent.click(button)
  const there = await within(newer).findByRole('list', { name: 'New lines' })
  expect(
    within(there)
      .getAllByRole('listitem')
      .map((one) => one.textContent),
  ).toEqual(['3/5 is left.', 'A new line'])
  const away = within(newer).getByRole('list', { name: 'Lines that went away' })
  expect(
    within(away)
      .getAllByRole('listitem')
      .map((one) => one.textContent),
  ).toEqual(['3/4 is left.'])
  expect(button).toHaveAttribute('aria-expanded', 'true')
  await userEvent.click(button)
  expect(within(newer).queryByRole('list', { name: 'New lines' })).toBeNull()
})

test('a list without a line is not shown, and a line is read in its own direction', async () => {
  await open({
    ...TWO,
    [`GET ${LEO}/a/content`]: holds('one'),
    [`GET ${LEO}/b/content`]: holds('one\nثلاثة أرباع'),
  })
  const [newer] = await items(2)
  const button = within(newer).getByRole('button', { name: /^What changed/ })
  expect(button).toHaveAccessibleName(`What changed ${ADDRESS}`)
  await userEvent.click(button)
  const list = await within(newer).findByRole('list')
  expect(list).toHaveAccessibleName('New lines')
  expect(within(list).getByRole('listitem')).toHaveAttribute('dir', 'auto')
  expect(within(newer).queryByText(/^And/)).toBeNull()
})

test.each(['a', 'b'])('never says what changed when %s did not come', async (lost) => {
  await open({ ...TWO, [`GET ${LEO}/${lost}/content`]: () => new Response('', { status: 502 }) })
  const [newer] = await items(2)
  await userEvent.click(within(newer).getByRole('button', { name: /^What changed/ }))
  expect(await within(newer).findByText(/^We cannot tell now what changed/)).toBeVisible()
  expect(within(newer).queryByRole('list')).toBeNull()
})

test('stops asking for the two texts when the comparison is closed', async () => {
  const { sent } = await open({ ...TWO, [`GET ${LEO}/a/content`]: () => new Promise(() => {}) })
  const [newer] = await items(2)
  const button = within(newer).getByRole('button', { name: /^What changed/ })
  await userEvent.click(button)
  expect(within(newer).getByText('Comparing…')).toBeVisible()
  await userEvent.click(button)
  expect(sent(`GET ${LEO}/a/content`)[0]?.options.signal?.aborted).toBe(true)
})

test.each([
  ['two files', kept('b'), kept('a', { kind: 'application/pdf' })],
  ['a file, then words', words('b'), kept('a')],
  ['words, then a file', kept('b'), words('a')],
])('%s cannot be compared here, and the page says how to', async (_case, ...pages) => {
  await open({ ...TWO, [`GET ${LEO}`]: gives(pages) })
  const [newer] = await items(2)
  expect(newer).toHaveTextContent('Open both to compare them.')
  expect(within(newer).queryByRole('button', { name: /^What changed/ })).toBeNull()
})

test.each<[string, string, string, RegExp, number]>([
  ['only the order changed', 'one\ntwo', 'two\none', /^The same lines, in another order/, 0],
  ['a line is there twice', 'one\ntwo', 'one\ntwo\none', /^one$/, 1],
  ['a line stays there twice', 'two\ntwo', 'two\ntwo\none', /^one$/, 1],
  [
    'many lines came',
    'one',
    Array.from({ length: 45 }, (_, n) => `l${n}`).join('\n'),
    /^And 30 more/,
    16,
  ],
])('compares line by line: %s', async (_case, before, after, says, count) => {
  await open({
    ...TWO,
    [`GET ${LEO}/a/content`]: holds(before),
    [`GET ${LEO}/b/content`]: holds(after),
  })
  const [newer] = await items(2)
  await userEvent.click(within(newer).getByRole('button', { name: /^What changed/ }))
  expect(await within(newer).findByText(says)).toBeVisible()
  expect(within(newer).queryAllByRole('listitem')).toHaveLength(count)
})
