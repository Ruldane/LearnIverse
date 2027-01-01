import { expect, type Page } from '@playwright/test'

import { haveChildren, openSpace, signIn } from './person'

/** Each test has its own children: the tests run at the same time, and what is kept stays between two runs. */
export async function openMat(page: Page, ...names: [string, ...string[]]) {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, ...names)
  await page.getByRole('link', { name: 'Open the folders' }).click()
  await page.getByRole('radio', { name: names[0], exact: true }).check()
  const kept = page.getByRole('region', { name: `Kept for ${names[0]}` })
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
