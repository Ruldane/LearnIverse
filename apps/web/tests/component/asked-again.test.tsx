import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'

import { besideEachOther, sourcesOf } from '../../src/features/imports/model/versions'
import { ADDRESS, came, failed, given, gives, gone, late } from './given-addresses'
import { document as kept, drawing, folder, LEO, type Reply } from './pages-from-school'
import { items, LOOK, on, open, TWO, words } from './versions-of-a-page'

beforeEach(() => {
  drawing()
})

test('a page that did not change says when it was last looked at, once', async () => {
  const { replies, sent } = await open({
    [`GET ${LEO}`]: gives([words('a')]),
    [`GET ${LEO}/imports`]: gives([came('1', 'a', on(2))]),
    [`POST ${LEO}/imports`]: gives(given('2', on(5)), 202),
  })
  const look = await folder().findByRole('button', { name: LOOK })
  expect(look).toHaveAccessibleName(`See if it has changed ${ADDRESS}`)
  expect(folder().queryByText(/^Looked at again/)).toBeNull()
  replies[`GET ${LEO}/imports`] = gives([given('2', on(5)), came('1', 'a', on(2))])
  await userEvent.click(look)
  expect(sent(`POST ${LEO}/imports`)[0]?.options.body).toBe(JSON.stringify({ address: ADDRESS }))
  expect(await folder().findByText('The site is being asked again.')).toBeVisible()
  expect(folder().queryByText('What you kept from it is still here.')).toBeNull()
  expect(look).toHaveFocus()

  replies[`GET ${LEO}/imports`] = gives([came('2', 'a', on(5)), came('1', 'a', on(2))])
  expect(await folder().findByText('The page has not changed.', undefined, late)).toBeVisible()
  const [page] = await items(1)
  expect(within(page).getAllByText(/^From the web/)).toHaveLength(1)
  expect(within(page).getByText(/^From the web/)).toHaveTextContent('January 2, 2027')
  expect(
    within(page).getByText('Looked at again, January 5, 2027: the page is still like this.'),
  ).toBeVisible()
  expect(folder().queryByText('The site is being asked again.')).toBeNull()
  expect(folder().queryByText('A page came from the web.')).toBeNull()
})

test('a page that changed comes beside the one that is kept, and nothing is erased', async () => {
  const { replies, sent } = await open({
    [`GET ${LEO}`]: gives([kept('c'), words('a')]),
    [`GET ${LEO}/imports`]: gives([came('1', 'a', on(2))]),
    [`POST ${LEO}/imports`]: gives(given('2', on(5)), 202),
  })
  const look = await folder().findByRole('button', { name: LOOK })
  replies[`GET ${LEO}/imports`] = gives([came('2', 'b', on(5)), came('1', 'a', on(2))])
  // As the server gives them: another photo came between the two.
  replies[`GET ${LEO}`] = gives([words('b'), kept('c'), words('a')])
  await userEvent.click(look)
  expect(await folder().findByText(/^The page has changed\. The other version/)).toBeVisible()
  const [newer, older, photo] = await items(3)
  expect(newer).toHaveTextContent(/Another version of a page that you kept/)
  expect(older).toHaveTextContent('The page has changed since. Another version came, January 5')
  expect(photo).toHaveTextContent(/^Photo/)
  expect(within(newer).getByRole('button', { name: LOOK })).toBeVisible()
  expect(within(older as HTMLElement).queryByRole('button', { name: LOOK })).toBeNull()
  for (const one of [newer, older])
    expect(within(one as HTMLElement).getByRole('button', { name: /^Erase/ })).toBeVisible()
  expect(sent('DELETE')).toEqual([])
})

test('a page that went back to what it was is the one of today', async () => {
  await open({
    ...TWO,
    [`GET ${LEO}/imports`]: gives([
      came('3', 'a', on(7)),
      came('2', 'b', on(5)),
      came('1', 'a', on(2)),
    ]),
  })
  const [today, other] = await items(2)
  expect(today).toHaveTextContent('Looked at again, January 7, 2027: the page is still like this.')
  expect(other).toHaveTextContent('The page has changed since. Another version came, January 7')
  expect(within(today).getByRole('button', { name: LOOK })).toBeVisible()
})

test('an older version never says that the page is still like this', async () => {
  await open({
    ...TWO,
    [`GET ${LEO}/imports`]: gives([
      came('3', 'b', on(7)),
      came('2', 'a', on(5)),
      came('1', 'a', on(2)),
    ]),
  })
  const [, older] = await items(2)
  expect(older).toHaveTextContent('The page has changed since. Another version came, January 7')
  expect(older).not.toHaveTextContent('Looked at again')
})

test('two addresses that say the opposite lose no page', async () => {
  const other = { address: 'https://other.example/', opened_address: 'https://other.example/' }
  await open({
    ...TWO,
    [`GET ${LEO}/imports`]: gives([
      came('4', 'a', { ...on(8), ...other }),
      came('3', 'b', { ...on(7), ...other }),
      came('2', 'b', on(5)),
      came('1', 'a', on(2)),
    ]),
  })
  expect(await items(2)).toHaveLength(2)
})

test('the same address written another way is the same page, another one is not', async () => {
  const capitals = ADDRESS.replace('https://school.example', 'HTTPS://School.Example')
  await open({
    ...TWO,
    [`GET ${LEO}`]: gives([words('c'), words('b'), words('a')]),
    [`GET ${LEO}/imports`]: gives([
      came('3', 'c', { ...on(6), address: `${ADDRESS}?page=2` }),
      came('2', 'b', { ...on(5), address: capitals }),
      came('1', 'a', on(2)),
    ]),
  })
  const [alone, newer] = await items(3)
  expect(alone).not.toHaveTextContent('Another version')
  expect(newer).toHaveTextContent('Another version of a page that you kept')
})

test('when the page is not there any more, what was kept is, and the reason too', async () => {
  const { replies, sent } = await open({
    [`GET ${LEO}`]: gives([words('a')]),
    [`GET ${LEO}/imports`]: gives([failed('2', 'not_found'), came('1', 'a', on(2))]),
    [`POST ${LEO}/imports`]: gives(given('3', on(6)), 202),
    [`DELETE ${LEO}/imports/2`]: gone,
  })
  expect(await folder().findByText(/^There is nothing at this address/)).toBeVisible()
  expect(folder().getByText('What you kept from it is still here.')).toBeVisible()
  expect(folder().queryByText('The site is being asked again.')).toBeNull()
  // Asked again from the document: the old reason would lie beside the new answer.
  replies[`GET ${LEO}/imports`] = gives([given('3', on(6)), came('1', 'a', on(2))])
  await userEvent.click(folder().getByRole('button', { name: LOOK }))
  await expect.poll(() => folder().queryByText(/^There is nothing at/)).toBeNull()
  expect(sent(`DELETE ${LEO}/imports/2`)).toHaveLength(1)
})

test('an address that failed the first time has nothing that was kept', async () => {
  await open({ [`GET ${LEO}/imports`]: gives([failed('1', 'not_found')]) })
  expect(await folder().findByText(/^There is nothing at this address/)).toBeVisible()
  expect(folder().queryByText('What you kept from it is still here.')).toBeNull()
})

test.each<[string, Reply, RegExp]>([
  ['the door is closed', gives({ code: 'web_closed' }, 409), /^The door was closed meanwhile/],
  ['there were too many', gives({ code: 'too_many_today' }, 409), /^The family gave 50/],
  ['nobody knows', () => new Response('', { status: 502 }), /^There was no clear answer/],
])('says beside the page why the site was not asked: %s', async (_case, reply, says) => {
  await open({
    [`GET ${LEO}`]: gives([words('a')]),
    [`GET ${LEO}/imports`]: gives([came('1', 'a', on(2))]),
    [`POST ${LEO}/imports`]: reply,
  })
  await userEvent.click(await folder().findByRole('button', { name: LOOK }))
  const [page] = await items(1)
  expect(await within(page).findByText(says)).toBeVisible()
})

test('only what this address failed to give leaves the list, and only once it was asked', async () => {
  const other = { ...failed('5', 'not_found'), address: 'https://other.example/' }
  const all = [given('4', on(5)), other, failed('2', 'too_slow'), came('1', 'a', on(2))]
  const { replies, sent } = await open({
    [`GET ${LEO}`]: gives([words('a')]),
    [`GET ${LEO}/imports`]: gives(all),
    [`POST ${LEO}/imports`]: gives({ code: 'web_closed' }, 409),
    [`DELETE ${LEO}/imports/2`]: gone,
  })
  const look = await folder().findByRole('button', { name: LOOK })
  await userEvent.click(look)
  expect(await folder().findByText(/^The door was closed meanwhile/)).toBeVisible()
  expect(sent(`DELETE ${LEO}/imports`)).toEqual([])

  let answer: (said: Response) => void = () => undefined
  replies[`POST ${LEO}/imports`] = () => new Promise((resolve) => (answer = resolve))
  await userEvent.click(look)
  expect(folder().queryByText(/^The door was closed meanwhile/)).toBeNull()
  answer(Response.json(given('4', on(5)), { status: 202 }))
  await expect.poll(() => sent(`DELETE ${LEO}/imports`).length).toBeGreaterThan(0)
  expect(sent(`DELETE ${LEO}/imports`).map(({ what }) => what)).toEqual([`DELETE ${LEO}/imports/2`])
})

test('what is said of one child is not said of another', async () => {
  const { replies } = await open({
    [`GET ${LEO}`]: gives([words('a')]),
    [`GET ${LEO}/imports`]: gives([given('2', on(5)), came('1', 'a', on(2))]),
  })
  expect(await folder().findByText('The site is being asked again.')).toBeVisible()
  replies[`GET ${LEO}/imports`] = gives([came('2', 'a', on(5)), came('1', 'a', on(2))])
  expect(await folder().findByText('The page has not changed.', undefined, late)).toBeVisible()
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  await screen.findByRole('region', { name: 'Kept for Mia' })
  expect(folder('Mia').queryByText('The page has not changed.')).toBeNull()
})

test('a search keeps its own order, and still says what is older', async () => {
  const found = (id: string) => ({ document_id: id, page: 0, lines: [{ line: 0, text: 'cake' }] })
  await open({
    ...TWO,
    [`POST ${LEO}/search`]: gives({
      found: [found('a'), found('b')],
      more: false,
      unread: 0,
      perhaps: [],
      by_meaning: true,
      not_yet: 0,
    }),
  })
  await items(2)
  await userEvent.type(screen.getByRole('searchbox'), 'cake{Enter}')
  await folder().findAllByText('cake')
  const [first, second] = folder().getAllByText(/^Words of a web page/, { selector: 'p, strong' })
  const shown = folder()
    .getAllByText(/version/)
    .map((one) => one.textContent)
  expect(first).not.toBe(second)
  expect(shown[0]).toMatch(/^The page has changed since/)
  expect(shown[1]).toMatch(/^Another version of a page/)
})

test('once the other version is erased, the one that stays can be asked about again', async () => {
  const { replies } = await open({ ...TWO, [`DELETE ${LEO}/b`]: gone })
  const [newer] = await items(2)
  replies[`GET ${LEO}`] = gives([words('a')])
  await userEvent.click(within(newer).getByRole('button', { name: /^Erase/ }))
  await userEvent.click(within(newer).getByRole('button', { name: 'Yes, erase it' }))
  const [left] = await items(1)
  expect(left).not.toHaveTextContent('The page has changed since')
  expect(within(left).getByRole('button', { name: LOOK })).toBeVisible()
})

test('two addresses that the browser cannot read are not the same page', async () => {
  await open({
    ...TWO,
    [`GET ${LEO}/imports`]: gives([
      came('2', 'b', { ...on(5), address: 'https://a b.example/' }),
      came('1', 'a', { ...on(2), address: 'https://c d.example/' }),
    ]),
  })
  await items(2)
  expect(folder().queryByText(/version/)).toBeNull()
})

test('what was erased is not said to be still here', async () => {
  const { replies } = await open({
    [`GET ${LEO}`]: gives([words('a')]),
    [`GET ${LEO}/imports`]: gives([failed('2', 'not_found'), came('1', 'a', on(2))]),
    [`DELETE ${LEO}/a`]: gone,
  })
  expect(await folder().findByText('What you kept from it is still here.')).toBeVisible()
  replies[`GET ${LEO}`] = gives([])
  await userEvent.click(folder().getByRole('button', { name: /^Erase/ }))
  await userEvent.click(folder().getByRole('button', { name: 'Yes, erase it' }))
  await expect.poll(() => folder().queryByText('What you kept from it is still here.')).toBeNull()
  expect(folder().getByText(/^There is nothing at this address/)).toBeVisible()
})

test('a folder of 200 pages that were often asked again is sorted at once', () => {
  const pages = Array.from({ length: 200 }, (_, n) => words(String(n)) as never)
  const imports = Array.from({ length: 4_000 }, (_, n) => {
    return came(String(n), String(n % 200), { address: `https://a.example/${n % 100}` }) as never
  })
  const start = performance.now()
  const sources = sourcesOf(imports)
  expect(besideEachOther(pages, sources)).toHaveLength(200)
  expect(sources.size).toBe(200)
  expect(performance.now() - start).toBeLessThan(500)
})

test('says the same in French', async () => {
  await open(TWO, 'fr')
  const region = within(await screen.findByRole('region', { name: 'Gardé pour Léo' }))
  expect(await region.findByText(/^La page a changé depuis/)).toHaveTextContent(
    'La page a changé depuis. Une autre version est arrivée, 5 janvier 2027.',
  )
  await userEvent.click(region.getByRole('button', { name: /^Ce qui a changé/ }))
  expect(await region.findByRole('list', { name: 'Lignes nouvelles' })).toBeVisible()
  expect(region.getByRole('list', { name: 'Lignes disparues' })).toBeVisible()
  expect(region.getByRole('button', { name: /^Voir si elle a changé/ })).toBeVisible()
})
