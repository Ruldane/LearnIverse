// @vitest-environment node
import { once } from 'node:events'
import type { AddressInfo } from 'node:net'

import { afterEach, expect, test, vi } from 'vitest'

import type { PdfRequest } from '../../renderer/request.ts'
import { createRenderer } from '../../renderer/server.ts'

const asked = { page: 'worksheet', locale: 'en', paper: 'a4', document: { title: 'A sheet' } }
const running: { close: () => void }[] = []
afterEach(() => running.splice(0).forEach((server) => server.close()))

async function start(make: (request: PdfRequest) => Promise<Uint8Array>) {
  vi.spyOn(console, 'log').mockImplementation(() => undefined)
  const server = createRenderer(make)
  running.push(server)
  await once(server.listen(0, '127.0.0.1'), 'listening')
  const address = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
  const send = (body: unknown, path = '/pdf') =>
    fetch(address + path, {
      method: 'POST',
      body: typeof body === 'string' ? body : JSON.stringify(body),
    })
  return { address, send }
}

test('gives the PDF of what it received', async () => {
  const make = vi.fn(async () => Buffer.from('%PDF-1.4'))
  const { send, address } = await start(make)
  const answer = await send(asked)
  expect([answer.status, answer.headers.get('content-type')]).toEqual([200, 'application/pdf'])
  expect(await answer.text()).toBe('%PDF-1.4')
  expect(make).toHaveBeenCalledWith(asked)
  expect((await fetch(`${address}/health`)).status).toBe(200)
  expect((await fetch(`${address}/pdf`)).status).toBe(404)
  expect((await send(asked, '/other')).status).toBe(404)
})

test.each([
  ['no JSON', '{'],
  ['nothing', 'null'],
  ['an unknown page', { ...asked, page: 'http://other/' }],
  ['a page of the language itself', { ...asked, page: 'constructor' }],
  ['an unknown language', { ...asked, locale: 'en&paper=letter' }],
  ['an unknown paper', { ...asked, paper: 'poster' }],
  ['no document', { ...asked, document: 'text' }],
  ['something more', { ...asked, address: 'http://other/' }],
])('refuses %s', async (_case, body) => {
  const make = vi.fn()
  const { send } = await start(make)
  expect((await send(body)).status).toBe(400)
  expect(make).not.toHaveBeenCalled()
})

test('refuses a document that is too large', async () => {
  const make = vi.fn()
  const { send } = await start(make)
  const answer = await send({ ...asked, document: { title: 'x'.repeat(300_000) } }).catch(
    () => null,
  )
  expect(answer?.status ?? 413).toBe(413)
  expect(make).not.toHaveBeenCalled()
})

test('refuses more than two at the same time, then works again', async () => {
  const ends: (() => void)[] = []
  const { send } = await start(
    () => new Promise((resolve) => ends.push(() => resolve(Buffer.from('%PDF-1.4')))),
  )
  const first = [send(asked), send(asked)]
  await vi.waitFor(() => expect(ends).toHaveLength(2))
  expect((await send(asked)).status).toBe(503)
  ends.forEach((end) => end())
  expect((await Promise.all(first)).map((one) => one.status)).toEqual([200, 200])
  const next = send(asked)
  await vi.waitFor(() => expect(ends).toHaveLength(3))
  ends[2]?.()
  expect((await next).status).toBe(200)
})

test('a failure gives no detail and frees the place', async () => {
  const { send } = await start(() => Promise.reject(new Error('A sheet at /srv/secret')))
  for (let turn = 0; turn < 3; turn += 1) {
    const answer = await send(asked)
    expect([answer.status, await answer.text()]).toEqual([500, ''])
  }
  // The text of a document never reaches the log.
  expect(JSON.stringify(vi.mocked(console.log).mock.calls)).not.toContain('A sheet')
})
