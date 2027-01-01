import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'

import { copy, cut, draft, failed, LEO, LESSON, open, press, says } from './lessons-page'
import { OF_MIA, PERMISSIONS } from './pages-from-school'
import { permission, permissions } from './permission-page'

const GET = `GET ${PERMISSIONS}`
const DELETE = `DELETE ${PERMISSIONS}/yes`
const ASK = 'Ask for a lesson'
const leaving = async () =>
  within(await screen.findByRole('region', { name: 'What leaves with your request' }))

test('before asking, an adult reads that no page leaves', async () => {
  open({})
  expect(await (await leaving()).findByText('No page from school leaves.')).toBeVisible()
  expect(screen.getByRole('button', { name: ASK })).toBeVisible()
  expect((await leaving()).getByRole('link', { name: 'Choose pages from school' })).toHaveAttribute(
    'href',
    '/library/import?lang=en',
  )
})

test('before asking, an adult reads every page that leaves, whole, and to whom', async () => {
  const other = permission({ id: 'other', page: 1, text: 'A second page.' })
  open({ [GET]: [says(permissions(permission(), other))] })
  const all = await (await leaving()).findAllByRole('listitem')
  expect(all.map((one) => one.querySelector('blockquote')?.textContent)).toEqual([
    'Exercise 4.\nWhat is 1/8 of 24?',
    'A second page.',
  ])
  expect((await leaving()).getByText(/Anthropic, the company/)).toBeVisible()
  expect((await leaving()).queryByText('No page from school leaves.')).toBeNull()
})

test('a page is taken back from here, before the request', async () => {
  const { sent } = open({
    [GET]: [says(permissions(permission()))],
    [DELETE]: [says(permissions())],
  })
  await press('Take it back')
  expect(await (await leaving()).findByText('No page from school leaves.')).toBeVisible()
  expect(screen.getByRole('region', { name: 'What leaves with your request' })).toHaveFocus()
  expect(sent(DELETE)).toHaveLength(1)
})

test('a page that no longer leaves says why, and does not count as leaving', async () => {
  open({ [GET]: [says(permissions(permission({ ended: 'changed' })))] })
  expect(await (await leaving()).findByText(/^This text was corrected after the yes/)).toBeVisible()
  expect((await leaving()).getByText('No page from school leaves.')).toBeVisible()
  expect((await leaving()).getByRole('button', { name: 'Remove it from this list' })).toBeVisible()
})

test('nobody asks without seeing what leaves', async () => {
  open({ [GET]: [cut, says(permissions())] })
  expect(await (await leaving()).findByText(/^We cannot show which pages/)).toBeVisible()
  expect(screen.queryByRole('button', { name: ASK })).toBeNull()
  await press('Look again')
  expect(await screen.findByRole('button', { name: ASK })).toBeVisible()
})

test('another child has other pages', async () => {
  open({
    [GET]: [says(permissions(permission()))],
    [`GET ${OF_MIA}`]: [says(permissions(permission({ text: 'Of Mia.' })))],
  })
  await (await leaving()).findByText(/Exercise 4/)
  await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Child' }), 'Mia')
  expect(await (await leaving()).findByText('Of Mia.')).toBeVisible()
  expect((await leaving()).queryByText(/Exercise 4/)).toBeNull()
})

test.each([
  [0, null],
  [1, 'One page from school was given for it.'],
  [3, '3 pages from school were given for it.'],
])('a lesson says how many pages were given for it: %i', async (pages, words) => {
  open({ [`GET ${LEO}`]: [says(draft({ pages }))] })
  await copy()
  if (words) expect(screen.getByText(words)).toBeVisible()
  else expect(screen.queryByText(/given for it/)).toBeNull()
})

test('a lesson that does not say how many pages were given is not shown', async () => {
  open({ [`GET ${LEO}`]: [says(draft({ pages: 'two' }))] })
  expect(await screen.findByText('This lesson cannot be shown.')).toBeVisible()
})

test('in the margin, a page is not one of our facts, and nobody says its language', async () => {
  const [first, second] = LESSON.explanations
  const explanations = [{ ...first, pages: ['Léa shares a cake.'] }, second]
  open({ [`GET ${LEO}`]: [says(draft({ pages: 1, lesson: { ...LESSON, explanations } }))] })
  const words = (await copy()).getByText('Léa shares a cake.')
  expect((await copy()).getByText('And on your page from school:')).toBeVisible()
  expect(words).not.toHaveAttribute('lang')
})

test('a lesson that stopped because of a page says so, and can be asked again', async () => {
  open({ [`GET ${LEO}`]: [says(failed('page_taken_back'))] })
  expect(await screen.findByText(/^A page from school was taken back or changed/)).toBeVisible()
  expect(await screen.findByRole('button', { name: ASK })).toBeVisible()
})
