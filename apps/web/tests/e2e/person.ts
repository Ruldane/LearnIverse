import { readFileSync } from 'node:fs'

import { expect, type Page } from '@playwright/test'

export const password = () => readFileSync('/run/secrets/identity_demo_password', 'utf8').trim()

export async function signIn(page: Page, name: string) {
  await page.goto('/')
  await page.getByRole('link', { name: 'Sign in' }).click()
  await page.locator('#username').fill(name)
  await page.locator('#password').fill(password())
  await page.locator('#kc-login').click()
  await expect(page.getByText('Yes, you are.')).toBeVisible()
}

/** Accounts and spaces stay between two runs, so the space may be open already. */
export async function openSpace(page: Page) {
  const answer = page.getByText(/^(Not opened yet|Yes, it is open)\.$/)
  await expect(answer).toBeVisible()
  if ((await answer.textContent())?.startsWith('Not')) {
    await page.getByRole('button', { name: 'Open my family space' }).press('Enter')
  }
  await expect(page.getByText('Yes, it is open.')).toBeVisible()
}

export const who = (page: Page) => page.getByRole('region', { name: 'Who is learning?' })

/** Profiles stay between two runs too. */
export async function haveChildren(page: Page, ...names: string[]) {
  await expect(who(page).getByRole('textbox')).toBeVisible()
  for (const name of names) {
    const open = who(page).getByRole('button', { name: `Open ${name}`, exact: true })
    if (!(await open.isVisible())) {
      await who(page).getByRole('textbox').fill(name)
      await who(page).getByRole('textbox').press('Enter')
    }
    await expect(open).toBeVisible()
  }
}

/** Each part and each word is measured, because the desk hides what leaves it. */
export const outOfScreen = (page: Page) =>
  page.evaluate(() => {
    const { clientWidth, scrollWidth } = document.documentElement
    const found = scrollWidth > clientWidth ? ['the page'] : []
    const nodes = document.createTreeWalker(document.body)
    for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
      const place = document.createRange()
      place.selectNode(node)
      if (place.getBoundingClientRect().right > clientWidth) found.push(node.textContent ?? '')
    }
    return found
  })

/** What the adult said stays between two runs. "What was missed" gives strips first, whatever former runs did. */
export async function startWith(page: Page, child: string, choice: string) {
  const brief = page.getByRole('region', { name: 'How should a lesson start?' })
  const line = (label: string) => brief.getByRole('combobox', { name: label })
  await line('Child').selectOption(child)
  await line('Subject').selectOption('Maths')
  await line('Start with').selectOption(choice)
  await line('When stuck, first give').selectOption('A question')
  await line('Time for a session').selectOption('15 minutes')
  await brief.getByRole('button', { name: 'Write it down' }).click()
  await expect(brief.getByText('Written down.')).toBeVisible()
}
