import { expect, test, type Page } from '@playwright/test'

import { startAgain } from './lesson'
import { fits, onTheMat } from './places'
import { haveChildren, openSpace, signIn } from './person'

/** What was played, as the browser itself tells it. This one has no voice: what is heard comes from our container. */
async function watchSounds(page: Page) {
  await page.addInitScript(() => {
    const heard: { seconds: number; rate: number; pitch: boolean }[] = []
    Object.defineProperty(window, 'heard', { value: heard })
    const Player = window.Audio
    window.Audio = class extends Player {
      constructor() {
        super()
        this.addEventListener('ended', () => {
          heard.push({
            seconds: this.duration,
            rate: this.playbackRate,
            pitch: this.preservesPitch,
          })
        })
      }
    }
  })
}
const heard = (page: Page) =>
  page.evaluate(
    () =>
      (window as unknown as { heard: { seconds: number; rate: number; pitch: boolean }[] }).heard,
  )
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

test(
  'a browser without a voice reads the lesson with ours, and nothing leaves the computer',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    const broken: string[] = []
    page.on('console', (message) => message.type() === 'error' && broken.push(message.text()))
    await watchSounds(page)
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Enzo')
    await button(page, 'Open Enzo').click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await onTheMat(page)
    await startAgain(page)
    expect(
      await page.evaluate(() =>
        'speechSynthesis' in window
          ? speechSynthesis.getVoices().filter(({ localService }) => localService).length
          : 0,
      ),
    ).toBe(0)

    const asked: string[] = []
    page.on('request', (request) => asked.push(request.url()))
    await button(page, 'Listen').focus()
    await page.keyboard.press('Enter')
    const marked = page.locator('[data-saying]')
    for (const passage of [
      /^Two strips have the same length/,
      /^1\/3 of the first strip/,
      /^1\/6 of the second strip/,
      /^I don’t know/,
    ]) {
      await expect(marked).toHaveText(passage, { timeout: 20_000 })
    }
    await expect(marked).toHaveCount(0)
    await expect(button(page, 'Listen')).toBeFocused()
    const all = await heard(page)
    expect(all).toHaveLength(4)
    // A whole question, then a few words.
    expect(all[0]?.seconds).toBeGreaterThan(4)
    expect(all[3]?.seconds).toBeLessThan(3)
    const origin = new URL(page.url()).origin
    expect(asked.filter((address) => !address.startsWith('blob:'))).toEqual(
      Array(4).fill(`${origin}/api/v1/speech`),
    )
    expect(broken).toEqual([])
    await fits(page)

    // The same sentence, slower, and with the same pitch.
    await button(page, 'Speed').click()
    await button(page, 'Slowly').click()
    await expect.poll(() => heard(page).then((sounds) => sounds.length)).toBe(5)
    expect((await heard(page))[4]).toMatchObject({ rate: 0.75, pitch: true })

    await button(page, 'Listen').click()
    await expect(marked).toHaveCount(1)
    await page.getByRole('link', { name: 'Français' }).click()
    await expect(marked).toHaveCount(0)
    await button(page, 'Écouter').click()
    // The first sentence of a language: its voice has to be read from the disk.
    await expect(marked).toHaveText(/^Deux bandes/, { timeout: 20_000 })
    await button(page, 'Arrêter').click()
    await expect(marked).toHaveCount(0)
  },
)

test(
  'our voice is down: the page says it, and the lesson goes on',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Enzo')
    await button(page, 'Open Enzo').click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await page.route('**/api/v1/speech', (route) => route.fulfill({ status: 503, json: {} }))
    await button(page, 'Listen').click()
    await expect(page.getByRole('alert')).toContainText('This voice does not work right now')
    await expect(page.locator('.statement')).toBeVisible()
    await fits(page)
    await page.unroute('**/api/v1/speech')
    await button(page, 'Listen').click()
    await expect(page.locator('[data-saying]')).toHaveCount(1)
    await expect(page.getByRole('alert')).toHaveCount(0)
  },
)
