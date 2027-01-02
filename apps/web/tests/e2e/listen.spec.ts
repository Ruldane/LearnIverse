import { expect, test, type Page } from '@playwright/test'

import { startAgain } from './lesson'
import { fits, onTheMat, places } from './places'
import { haveChildren, openSpace, signIn, who } from './person'

const listen = (page: Page) => page.getByRole('button', { name: 'Listen', exact: true })
const stop = (page: Page) => page.getByRole('button', { name: 'Stop', exact: true })

/** This browser has no voice: one is given to it, that ends a passage when the test says so. Real ones are tried by hand. */
async function giveAVoice(page: Page) {
  await page.addInitScript(() => {
    const voice = { name: 'near', lang: 'en-GB', localService: true, default: true }
    const far = { name: 'far', lang: 'en-US', localService: false, default: true }
    const heard: string[] = []
    let now: SpeechSynthesisUtterance | undefined
    const event = {} as SpeechSynthesisEvent
    Object.defineProperty(window, 'heard', { value: heard })
    Object.defineProperty(window, 'endPassage', { value: () => now?.onend?.(event) })
    Object.defineProperty(window, 'SpeechSynthesisUtterance', {
      value: class {
        text: string
        constructor(text: string) {
          this.text = text
        }
      },
    })
    Object.defineProperty(window, 'speechSynthesis', {
      value: Object.assign(new EventTarget(), {
        getVoices: () => [far, voice],
        cancel: () => (now = undefined),
        speak: (words: SpeechSynthesisUtterance) => {
          now = words
          heard.push(`${words.voice?.name}: ${words.text}`)
          window.setTimeout(() => words.onstart?.(event))
        },
      }),
    })
  })
}

const endPassage = (page: Page) =>
  page.evaluate(() => {
    ;(window as unknown as { endPassage: () => void }).endPassage()
  })
const heard = (page: Page) => page.evaluate(() => (window as unknown as { heard: string[] }).heard)

test(
  'a child listens to the lesson in each place, and nothing asks for the network',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Yara')
    await who(page).getByRole('button', { name: 'Open Yara', exact: true }).click()
    await page.getByRole('link', { name: 'Open the lesson' }).click()
    await onTheMat(page)
    await startAgain(page)
    // The browser of the tests has no voice at all: no promise is made.
    await expect(listen(page)).toHaveCount(0)

    await giveAVoice(page)
    for (const place of ['On the mat', 'At the harbour', 'In the workshop']) {
      await places(page).getByRole('button', { name: place }).click()
      await page.reload()
      await expect(page.locator('.statement')).toBeVisible()
      const asked: string[] = []
      page.on('request', (request) => asked.push(request.url()))
      await listen(page).focus()
      await page.keyboard.press('Enter')
      const marked = page.locator('[data-saying]')
      await expect(marked).toHaveText(/^Two strips have the same length/)
      await expect(marked).toHaveCSS('text-decoration-line', 'underline')
      await expect(stop(page)).toBeFocused()
      for (const passage of ['1/3 of the first strip', '1/6 of the second strip', 'I don’t know']) {
        await endPassage(page)
        await expect(marked).toHaveText(passage)
      }
      await endPassage(page)
      await expect(listen(page)).toBeFocused()
      await expect(marked).toHaveCount(0)
      expect(await heard(page)).toEqual([
        expect.stringMatching(/^near: Two strips .* one third of the first one and one sixth/),
        'near: one third of the first strip',
        'near: one sixth of the second strip',
        'near: I don’t know',
      ])
      expect(asked).toEqual([])
      await fits(page)
    }

    await listen(page).click()
    await expect(page.locator('[data-saying]')).toHaveCount(1)
    await page.getByRole('link', { name: 'Français' }).click()
    await expect(page.locator('[data-saying]')).toHaveCount(0)
  },
)
