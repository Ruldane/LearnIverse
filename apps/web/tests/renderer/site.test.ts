// @vitest-environment node
import { expect, test } from 'vitest'

import { addressOf, answerTo, type Site } from '../../renderer/site.ts'

const file = (text: string, type: string) => ({ body: Buffer.from(text), type })
const site: Site = new Map([
  ['/index.html', file('page', 'text/html')],
  ['/assets/a.js', file('script', 'text/javascript')],
])
const sheet = { page: 'worksheet', locale: 'fr', paper: 'a4', document: { title: 'A' } } as const
const key = { ...sheet, page: 'answers' } as const
const said = (address: string, request: typeof sheet | typeof key = sheet) =>
  answerTo(new URL(address, addressOf(request)).href, site, request)?.body.toString()

test('has one address for each document', () => {
  expect(new URL(addressOf(sheet)).pathname).toBe('/print')
  expect(new URL(addressOf(key)).pathname).toBe('/print/answers')
  expect(new URL(addressOf(sheet)).search).toBe('?lang=fr&paper=a4')
})

test('answers its page, its files and the document that it received', () => {
  expect(said(addressOf(sheet))).toBe('page')
  expect(said('/assets/a.js')).toBe('script')
  expect(said('/api/v1/worksheets/unit_fractions?locale=fr')).toBe('{"title":"A"}')
  expect(said('/api/v1/worksheets/unit_fractions/answers?locale=fr', key)).toBe('{"title":"A"}')
})

test.each([
  'http://other/print?lang=fr&paper=a4',
  'https://learniverse.invalid/print',
  'file:///etc/passwd',
  'http://api:8000/api/v1/me',
  '/',
  '/index.html',
  '/assets/../package.json',
  '/assets/b.js',
  '/api/v1/me',
  '/api/v1/worksheets/unit_fractions/answers?locale=fr',
])('gives nothing at %s', (address) => {
  expect(said(address)).toBeUndefined()
})
