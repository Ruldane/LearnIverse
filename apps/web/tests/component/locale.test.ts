import { expect, test } from 'vitest'

import { chooseLocale } from '../../src/shared/i18n/locale'

test.each([
  ['?lang=fr', ['en-US'], 'fr', 'the address wins'],
  ['', ['fr-CA', 'en'], 'fr', 'then the browser, whatever the region'],
  ['', ['de', 'fr'], 'fr', 'the first language that exists'],
  ['?lang=xx', ['de'], 'en', 'English when nothing matches'],
])('with %s and %j the page is in %s: %s', (search, preferred, expected) => {
  expect(chooseLocale(search, preferred)).toBe(expected)
})

test('both languages hold exactly the same texts', () => {
  const files = import.meta.glob<object>('../../src/locales/**/*.json', {
    eager: true,
    import: 'default',
  })
  const of = (locale: string) =>
    Object.entries(files)
      .filter(([name]) => name.includes(`/locales/${locale}`))
      .map(([name, texts]) => [name.replace(`/locales/${locale}`, ''), paths(texts)])
      .sort()
  expect(of('en').length).toBeGreaterThan(7)
  expect(of('fr')).toEqual(of('en'))
})

function paths(value: unknown, prefix = ''): string[] {
  if (typeof value !== 'object' || value === null) return [prefix]
  return Object.entries(value)
    .flatMap(([key, inner]) => paths(inner, `${prefix}.${key}`))
    .sort()
}
