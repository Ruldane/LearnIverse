import { expect, test } from 'vitest'

import { chooseLocale } from '../../src/shared/i18n/locale'
import en from '../../src/locales/en.json'
import enPages from '../../src/locales/en/pages.json'
import fr from '../../src/locales/fr.json'
import frPages from '../../src/locales/fr/pages.json'

test.each([
  ['?lang=fr', ['en-US'], 'fr', 'the address wins'],
  ['', ['fr-CA', 'en'], 'fr', 'then the browser, whatever the region'],
  ['', ['de', 'fr'], 'fr', 'the first language that exists'],
  ['?lang=xx', ['de'], 'en', 'English when nothing matches'],
])('with %s and %j the page is in %s: %s', (search, preferred, expected) => {
  expect(chooseLocale(search, preferred)).toBe(expected)
})

test('both languages hold exactly the same texts', () => {
  expect(paths(fr)).toEqual(paths(en))
  expect(paths(frPages)).toEqual(paths(enPages))
})

function paths(value: unknown, prefix = ''): string[] {
  if (typeof value !== 'object' || value === null) return [prefix]
  return Object.entries(value)
    .flatMap(([key, inner]) => paths(inner, `${prefix}.${key}`))
    .sort()
}
