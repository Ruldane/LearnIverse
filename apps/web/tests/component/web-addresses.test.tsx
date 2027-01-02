import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'

import {
  ADDRESS,
  at,
  bring,
  came,
  failed,
  given,
  gives,
  gone,
  label,
  late,
  open,
  way,
  write,
} from './given-addresses'
import { document as kept, drawing, folder, LEO, MIA, WEB, type Reply } from './pages-from-school'

beforeEach(() => {
  drawing()
})

test('an address goes to the folder of the child, and its document takes its place', async () => {
  const { replies, sent } = open({ [`POST ${LEO}/imports`]: gives(given('1'), 202) })
  const field = await write()
  replies[`GET ${LEO}/imports`] = gives([given('1', { state: 'running' })])
  await bring()
  expect(await label().findByText(/^It is on its way to the folder of/)).toHaveTextContent(
    'It is on its way to the folder of Léo.',
  )
  expect(field).toHaveValue('')
  expect(field).toHaveFocus()
  const [asked] = sent(`POST ${LEO}/imports`)
  expect(asked?.options.body).toBe(JSON.stringify({ address: ADDRESS }))
  expect(await (await way()).findByText('It is coming.')).toBeVisible()
  expect((await way()).getByText('school.example')).toBeVisible()

  replies[`GET ${LEO}/imports`] = gives([came('1', 'a')])
  replies[`GET ${LEO}`] = gives([kept('a', { kind: 'application/pdf' })])
  expect(await folder().findByText('A page came from the web.', undefined, late)).toBeVisible()
  expect(await folder().findByText(/^PDF/)).toBeVisible()
  expect(folder().queryByRole('list', { name: 'On its way' })).toBeNull()
  expect(folder().getByText(/^From the web/)).toHaveTextContent(ADDRESS)
  const times = sent(`GET ${LEO}/imports`).length
  await new Promise((resolve) => setTimeout(resolve, 1_500))
  expect(sent(`GET ${LEO}/imports`)).toHaveLength(times)
})

test('an address sent with the keyboard leaves once', async () => {
  const { sent } = open({ [`POST ${LEO}/imports`]: () => new Promise(() => undefined) })
  await write(`${ADDRESS}{Enter}{Enter}`)
  expect(sent(`POST ${LEO}/imports`)).toHaveLength(1)
  expect(screen.getByRole('button', { name: 'Bring it for Léo' })).toBeDisabled()
  expect(screen.queryByText(/on its way to the folder/)).toBeNull()
})

test.each<[string, Reply, RegExp]>([
  ['it is not one', gives({ code: 'invalid_request' }, 422), /^This is not an address/],
  ['there were too many', gives({ code: 'too_many_today' }, 409), /^The family gave 50/],
  ['the person is out', gives({ code: 'not_signed_in' }, 401), /^This cannot be done now/],
  ['the server is down', () => new Response('', { status: 502 }), /^There was no clear answer/],
  ['the reason is new', gives({ code: 'surprise' }, 500), /^There was no clear answer/],
  ['another thing answers', gives({ id: '1' }, 202), /^There was no clear answer/],
])('what was written stays when %s', async (_case, reply, words) => {
  const { sent } = open({ [`POST ${LEO}/imports`]: reply })
  const field = await write()
  await bring()
  expect(await label().findByText(words)).toBeVisible()
  expect(field).toHaveValue(ADDRESS)
  expect(screen.queryByText(/on its way to the folder/)).toBeNull()
  // After an answer that was lost, the list says if the address left.
  expect(sent(`GET ${LEO}/imports`)).toHaveLength(String(words).includes('clear') ? 2 : 1)
})

test('when another adult closed the door, the page says so and the field goes', async () => {
  const { replies } = open({ [`POST ${LEO}/imports`]: gives({ code: 'web_closed' }, 409) })
  await write()
  replies[`GET ${WEB}`] = gives({
    opens: 'closed',
    changes: [{ opens: 'closed', by_me: false, at }],
  })
  await bring()
  expect(await label().findByText(/^The door was closed meanwhile/)).toBeVisible()
  expect(await label().findByText(/^Closed by another adult/)).toBeVisible()
  expect(screen.queryByLabelText(/^Address/)).toBeNull()
})

test('another child keeps what was written, and not what was said', async () => {
  const { sent } = open({
    [`POST ${LEO}/imports`]: gives(given('1'), 202),
    [`POST ${MIA}/imports`]: gives(given('2'), 202),
  })
  await write()
  await bring()
  expect(await label().findByText(/^It is on its way/)).toBeVisible()
  await write(ADDRESS)
  await userEvent.click(screen.getByRole('radio', { name: 'Mia' }))
  expect(screen.queryByText(/on its way to the folder/)).toBeNull()
  expect(folder('Mia').queryByText('school.example')).toBeNull()
  expect(screen.getByLabelText(/^Address/)).toHaveValue(ADDRESS)
  await bring('Mia')
  expect(await label().findByText(/^It is on its way/)).toHaveTextContent('Mia')
  expect(sent(`POST ${MIA}/imports`)).toHaveLength(1)
})

test.each([
  ['too_slow', 'The site did not answer in time.', true],
  ['unreachable', 'The site did not answer in time.', true],
  ['unavailable', 'It did not work here. The address is not the reason.', true],
  ['worker_lost', 'It did not work here. The address is not the reason.', true],
  ['a_new_code', 'It did not work here. The address is not the reason.', true],
  ['web_not_set_up', /^This installation of Learniverse has no way to the web/, true],
  ['web_closed', /^The door of your family was closed meanwhile/, true],
  ['no_room', /^The family has no room left/, true],
  ['not_found', /^There is nothing at this address/, false],
  ['not_public', /^This address leads inside a private network/, false],
  ['not_an_address', /^This address cannot be opened/, false],
  ['not_secure', /^The site could not prove who it is/, false],
  ['refused_by_site', /^This site refuses programs/, false],
  ['too_many_moves', /^The site sends from one address/, false],
  ['web_page', /^This is a web page/, true],
  ['no_text', /^No text was found/, false],
  ['unknown_type', /^This is not a web page, a PDF/, false],
  ['not_that_type', /^This is not a web page, a PDF/, false],
  ['too_large', /^This file is too large/, false],
  ['too_many_points', /^This file is too large/, false],
  ['unreadable', /^This file is damaged/, false],
])('says why it did not come: %s', async (code, words, again) => {
  open({ [`GET ${LEO}/imports`]: gives([failed('1', code)]) })
  const list = await way()
  expect(list.getByText(words)).toBeVisible()
  expect(list.queryAllByRole('button', { name: /^Try again/ })).toHaveLength(again ? 1 : 0)
  expect(list.getByRole('button', { name: /^Take it off the list/ })).toBeVisible()
})

test('tries again, and the one that failed leaves the list', async () => {
  const { replies, sent } = open({
    [`GET ${LEO}/imports`]: gives([failed('1', 'too_slow')]),
    [`POST ${LEO}/imports`]: gives(given('2'), 202),
    [`DELETE ${LEO}/imports/1`]: gone,
  })
  const again = (await way()).getByRole('button', { name: /^Try again/ })
  replies[`GET ${LEO}/imports`] = gives([given('2')])
  await userEvent.click(again)
  expect(await folder().findByText('It waits for its turn.')).toBeVisible()
  await expect.poll(() => folder().queryByText('The site did not answer in time.')).toBeNull()
  expect(sent(`DELETE ${LEO}/imports/1`)).toHaveLength(1)
  expect(screen.getByRole('region', { name: 'Kept for Léo' })).toHaveFocus()
})

test('when trying again is refused, the one that failed stays with its reason', async () => {
  const { sent } = open({
    [`GET ${LEO}/imports`]: gives([failed('1', 'too_slow')]),
    [`POST ${LEO}/imports`]: gives({ code: 'too_many_today' }, 409),
  })
  await userEvent.click((await way()).getByRole('button', { name: /^Try again/ }))
  expect(await folder().findByText(/^The family gave 50/)).toBeVisible()
  expect(folder().getByText('The site did not answer in time.')).toBeVisible()
  expect(sent(`DELETE ${LEO}/imports`)).toEqual([])
})

test('takes an address off the list, also while it waits', async () => {
  const { replies, sent } = open({
    [`GET ${LEO}/imports`]: gives([given('1')]),
    [`DELETE ${LEO}/imports/1`]: gone,
  })
  const forget = (await way()).getByRole('button', { name: /^Take it off the list https/ })
  replies[`GET ${LEO}/imports`] = gives([])
  await userEvent.click(forget)
  await expect.poll(() => folder().queryByRole('list', { name: 'On its way' })).toBeNull()
  expect(sent(`DELETE ${LEO}/imports/1`)).toHaveLength(1)
  expect(screen.getByRole('region', { name: 'Kept for Léo' })).toHaveFocus()
})

test('when it came just before, it is kept and shown', async () => {
  const { replies } = open({
    [`GET ${LEO}/imports`]: gives([given('1')]),
    [`DELETE ${LEO}/imports/1`]: gone,
  })
  const forget = (await way()).getByRole('button', { name: /^Take it off the list/ })
  replies[`GET ${LEO}/imports`] = gives([came('1', 'a')])
  replies[`GET ${LEO}`] = gives([kept('a')])
  await userEvent.click(forget)
  expect(await folder().findByText(/^Photo/)).toBeVisible()
  expect(folder().getByText(/^From the web/)).toBeVisible()
})

test('does not say that it left the list without a clear answer', async () => {
  open({
    [`GET ${LEO}/imports`]: gives([failed('1', 'not_found')]),
    [`DELETE ${LEO}/imports/1`]: () => new Response('', { status: 502 }),
  })
  await userEvent.click((await way()).getByRole('button', { name: /^Take it off/ }))
  expect(await folder().findByText(/^There was no clear answer/)).toBeVisible()
  expect((await way()).getByText('school.example')).toBeVisible()
})

test('a document says each address that it comes from, and none is a link', async () => {
  const moved = 'https://files.example/2027/paper.pdf'
  open({
    [`GET ${LEO}`]: gives([kept('a'), kept('b')]),
    [`GET ${LEO}/imports`]: gives([
      came('2', 'a', { address: 'https://other.example/a', opened_address: moved }),
      came('1', 'a'),
    ]),
  })
  const [first, second] = await folderItems()
  const from = within(first as HTMLElement).getAllByText(/^From the web/)
  expect(from).toHaveLength(2)
  expect(from[0]).toHaveTextContent('https://other.example/a')
  expect(from[1]).toHaveTextContent(ADDRESS)
  expect(from[0]).toHaveTextContent('January 2, 2027')
  expect(within(first as HTMLElement).getAllByText(/^The site sent us on to/)).toHaveLength(1)
  expect(first).toHaveTextContent(`The site sent us on to: ${moved}`)
  expect(second).not.toHaveTextContent('From the web')
  expect(within(first as HTMLElement).queryByRole('link')).toBeNull()
})

test('in French, the two sentences end with their own colon', async () => {
  const moved = 'https://files.example/paper.pdf'
  open(
    {
      [`GET ${LEO}`]: gives([kept('a')]),
      [`GET ${LEO}/imports`]: gives([came('1', 'a', { opened_address: moved })]),
    },
    'fr',
  )
  const from = await screen.findByText(/^Vient du web/)
  expect(from.textContent).toBe(`Vient du web, 2 janvier 2027\u00a0: ${ADDRESS}`)
  expect(screen.getByText(/^Le site nous a envoyés/).textContent).toContain('vers\u00a0: https')
})

test('an answer that comes late does not take the keyboard from another gesture', async () => {
  let answer: (said: Response) => void = () => undefined
  open({ [`POST ${LEO}/imports`]: () => new Promise((resolve) => (answer = resolve)) })
  await write()
  await bring()
  const mia = screen.getByRole('radio', { name: 'Mia' })
  await userEvent.click(mia)
  answer(Response.json(given('1'), { status: 202 }))
  await expect
    .poll(() => screen.getByRole('button', { name: 'Bring it for Mia' }).hasAttribute('disabled'))
    .toBe(false)
  expect(mia).toHaveFocus()
})

test('the same address written another way is not a move', async () => {
  open({
    [`GET ${LEO}`]: gives([kept('a')]),
    [`GET ${LEO}/imports`]: gives([
      came('1', 'a', {
        address: 'HTTPS://School.example',
        opened_address: 'https://school.example/',
      }),
    ]),
  })
  const [first] = await folderItems()
  expect(first).toHaveTextContent('HTTPS://School.example')
  expect(first).not.toHaveTextContent('sent us on')
})

async function folderItems() {
  await screen.findByRole('region', { name: 'Kept for Léo' })
  await folder().findAllByText(/^From the web/)
  return folder().getAllByRole('listitem')
}

test.each<[string, Reply]>([
  ['the server is down', () => new Response('', { status: 502 })],
  ['it is not a list', gives({})],
  ['a state is unknown', gives([given('1', { state: 'lost' })])],
  ['it is done without a document', gives([given('1', { state: 'completed' })])],
  ['no site answered', gives([came('1', 'a', { opened_address: null })])],
  ['nobody knows when it answered', gives([came('1', 'a', { opened_at: null })])],
  ['its document has no name', gives([came('1', 'a', { document_id: 7 })])],
  ['it failed without a reason', gives([given('1', { state: 'failed' })])],
  ['a day is not one', gives([given('1', { asked_at: 'soon' })])],
])('does not let think that a page was sent by somebody when %s', async (_case, reply) => {
  open({ [`GET ${LEO}`]: gives([kept('a')]), [`GET ${LEO}/imports`]: reply })
  await screen.findByRole('region', { name: 'Kept for Léo' })
  expect(
    await folder().findByText(/^We cannot tell now which pages come from the web/),
  ).toBeVisible()
  expect(folder().getAllByRole('listitem')).toHaveLength(1)
})

test('what is known stays when the next answer is lost, and the page asks again', async () => {
  const { replies, sent } = open({ [`GET ${LEO}/imports`]: gives([given('1')]) })
  expect((await way()).getByText('It waits for its turn.')).toBeVisible()
  replies[`GET ${LEO}/imports`] = () => new Response('', { status: 502 })
  await expect.poll(() => sent(`GET ${LEO}/imports`).length, late).toBeGreaterThan(1)
  expect((await way()).getByText('It waits for its turn.')).toBeVisible()
  replies[`GET ${LEO}/imports`] = gives([failed('1', 'not_found')])
  expect(
    await folder().findByText(/^There is nothing at this address/, undefined, late),
  ).toBeVisible()
})

test('says the same in French', async () => {
  open({ [`GET ${LEO}/imports`]: gives([failed('1', 'web_page')]) }, 'fr')
  const list = await screen.findByRole('list', { name: 'En route' })
  expect(within(list).getByText(/^C’est une page web/)).toBeVisible()
  expect(within(list).getByRole('button', { name: /^Retirer de la liste/ })).toBeVisible()
})
