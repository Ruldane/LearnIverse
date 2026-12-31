import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { expect, test } from 'vitest'

const web = path.resolve(import.meta.dirname, '../..')

const { status, stdout } = spawnSync(
  path.join(web, 'node_modules/.bin/depcruise'),
  ['--config', path.join(web, '.dependency-cruiser.mjs'), '--no-cache', 'src'],
  { cwd: path.join(import.meta.dirname, 'forbidden'), encoding: 'utf8' },
)

test.each([
  ['routes-below-app', 'src/routes/page.ts'],
  ['design-knows-no-business', 'src/design/button.ts'],
  ['shared-knows-no-business', 'src/shared/format.ts'],
  ['other-feature-through-its-public-file', 'src/features/one/ui/panel.ts'],
  ['feature-through-its-public-file', 'src/design/button.ts'],
  ['no-cycle', 'src/features/two/'],
])('the rule %s refuses %s', (rule, file) => {
  expect(status).not.toBe(0)
  expect(stdout).toMatch(new RegExp(`error ${rule}: ${file}`))
})
