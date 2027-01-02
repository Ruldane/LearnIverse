import { expect, test } from 'vitest'

import { spoken } from '../../src/features/voice/model/spoken'

test.each([
  ['1/3 of the first strip', 'en', 'one third of the first strip'],
  ['You take 1/2 and 3/4.', 'en', 'You take one half and 3 quarters.'],
  ['1/12 or 1/13?', 'en', 'one twelfth or 1 over 13?'],
  ['1/3 de la première bande', 'fr', 'un tiers de la première bande'],
  ['Compare 1/6 et 2/5.', 'fr-FR', 'Compare un sixième et 2 cinquièmes.'],
  ['1/20', 'fr', '1 sur 20'],
  // No sentence of ours has them, and a wrong name is worse than the signs.
  ['1/3 del primero', 'es', '1/3 del primero'],
  ['1/0, 1/1 and 2027/11/12', 'en', '1/0, 1/1 and 2027/11/12'],
  ['The strip is cut into 3 equal parts.', 'en', 'The strip is cut into 3 equal parts.'],
])('"%s" in %s is heard as "%s"', (text, language, heard) => {
  expect(spoken(text, language)).toBe(heard)
})
