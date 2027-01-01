import { expect, type Page } from '@playwright/test'

import { haveChildren, openSpace, signIn } from './person'

/** Each test has its own children: the tests run at the same time, and what is kept stays between two runs. */
export async function openMat(page: Page, ...names: [string, ...string[]]) {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, ...names)
  await page.getByRole('link', { name: 'Open the folders' }).click()
  return emptyFolder(page, names[0])
}

/** The folder of this child, without what the last run kept. */
export async function emptyFolder(page: Page, name: string) {
  await page.getByRole('radio', { name, exact: true }).check()
  const kept = page.getByRole('region', { name: `Kept for ${name}` })
  await expect(kept.getByText('Checking…')).toHaveCount(0)
  while (await kept.getByRole('listitem').count()) {
    const before = await kept.getByRole('listitem').count()
    await kept
      .getByRole('button', { name: /^Erase/ })
      .first()
      .click()
    await page.getByRole('button', { name: 'Yes, erase it' }).click()
    await expect(kept.getByRole('listitem')).toHaveCount(before - 1)
  }
  return kept
}
