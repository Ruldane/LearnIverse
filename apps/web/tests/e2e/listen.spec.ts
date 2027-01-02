import { expect, test, type Page } from '@playwright/test'

import { startAgain } from './lesson'
import { fits, onTheMat, places } from './places'
import { haveChildren, openSpace, signIn, who } from './person'

const listen = (page: Page) => page.getByRole('button', { name: 'Listen', exact: true })
const stop = (page: Page) => page.getByRole('button', { name: 'Stop', exact: true })

/** This browser has no voice: one is given to it, that ends a passage when the test says so. Real ones are tried by hand. */
async function giveVoices(page: Page, ...near: string[]) {
  await page.addInitScript((names) => {
    const voiceOf = (name: string, localService: boolean) => ({
      name,
      voiceURI: name,
      lang: 'en-GB',
      localService,
      default: !localService,
    })
    const voices = [voiceOf('far', false), ...names.map((name) => voiceOf(name, true))]
    const heard: string[] = []
    const rates: number[] = []
    Object.defineProperty(window, 'rates', { value: rates })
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
        getVoices: () => voices,
        cancel: () => (now = undefined),
        speak: (words: SpeechSynthesisUtterance) => {
          now = words
          heard.push(`${words.voice?.name}: ${words.text}`)
          rates.push(words.rate)
          window.setTimeout(() => words.onstart?.(event))
        },
      }),
    })
  }, near)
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

    await giveVoices(page, 'near')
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

const voiceAndSpeed = (page: Page) => page.getByRole('button', { name: 'Voice and speed' })
const rates = (page: Page) => page.evaluate(() => (window as unknown as { rates: number[] }).rates)
const choice = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

async function openFor(page: Page, child: string) {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, child)
  await who(page)
    .getByRole('button', { name: `Open ${child}`, exact: true })
    .click()
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  await expect(page.locator('.statement')).toBeVisible()
}

test(
  'a child hears a voice and a speed, chooses them, and finds the speed on another device',
  { tag: '@up' },
  async ({ page, browser }) => {
    test.slow()
    await giveVoices(page, 'Ann', 'Bob')
    await openFor(page, 'Zita')
    // The button stays under the finger that opens it.
    for (const width of [360, 1000]) {
      await page.setViewportSize({ width, height: 900 })
      const before = await voiceAndSpeed(page).boundingBox()
      await voiceAndSpeed(page).click()
      await expect(choice(page, 'Slowly')).toBeVisible()
      expect(await voiceAndSpeed(page).boundingBox()).toEqual(before)
      await voiceAndSpeed(page).click()
      await expect(choice(page, 'Slowly')).toHaveCount(0)
    }
    await voiceAndSpeed(page).focus()
    await page.keyboard.press('Enter')
    for (const place of ['On the mat', 'At the harbour', 'In the workshop']) {
      await places(page).getByRole('button', { name: place }).click()
      await fits(page)
    }
    // The next gesture after the button is the first voice.
    await voiceAndSpeed(page).focus()
    await page.keyboard.press('Tab')
    await expect(choice(page, '1. Ann')).toBeFocused()
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await expect(choice(page, '2. Bob')).toHaveAttribute('aria-pressed', 'true')
    // What is pointed at does not look chosen.
    await choice(page, '1. Ann').hover()
    await expect(choice(page, '1. Ann')).toHaveCSS('background-color', 'rgb(255, 255, 255)')
    for (const speed of ['Faster', 'Slowly']) {
      const answered = page.waitForResponse(/view_choose/)
      await choice(page, speed).click()
      const answer = await answered
      expect(answer.status()).toBe(200)
      expect(answer.request().postData()).not.toContain('Bob')
    }
    expect(await heard(page)).toEqual(Array(3).fill('Bob: Hello. This is how I read your lesson.'))

    await page.reload()
    await listen(page).click()
    await expect.poll(() => heard(page)).toEqual([expect.stringMatching(/^Bob: /)])
    expect((await rates(page)).at(-1)).toBe(0.6)

    const other = await browser.newContext()
    const elsewhere = await other.newPage()
    await giveVoices(elsewhere, 'Cleo', 'Dan')
    await openFor(elsewhere, 'Zita')
    await listen(elsewhere).click()
    await expect.poll(() => heard(elsewhere)).toEqual([expect.stringMatching(/^Cleo: /)])
    expect(await rates(elsewhere)).toEqual([0.6])
    await other.close()
  },
)
