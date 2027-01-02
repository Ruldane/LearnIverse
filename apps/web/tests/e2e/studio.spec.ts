import { expect, test, type Page } from '@playwright/test'

import { button, closeFor, microphones, tracks, watchTracks } from './microphone'
import { pagesOf } from './paper'
import { haveChildren, openSpace, signIn, who } from './person'
import { fits } from './places'

const at = new URL(process.env.BASE_URL ?? 'http://127.0.0.1:8080').host
// The microphone of Chromium for tests plays one file: a voice made by our own program says "Where is the volcano
// shelf?". Nobody is recorded.
test.use({
  launchOptions: {
    args: [
      `--host-resolver-rules=MAP ${at} edge:8080`,
      '--use-fake-device-for-media-stream',
      '--use-fake-ui-for-media-stream',
      `--use-file-for-fake-audio-capture=${import.meta.dirname}/sounds/volcano-shelf.wav`,
    ],
  },
})

const SAY = 'Hold and say your line'
const OPEN = 'The microphone is open. Say one of the three lines.'
const bubble = (page: Page) => page.locator('.bubble')
const passages = (page: Page) => page.locator('.score li')
const lines = (page: Page) => page.locator('.lines-to-say button')

async function openStudio(page: Page, child: string) {
  await who(page)
    .getByRole('button', { name: `Open ${child}`, exact: true })
    .click()
  await page.getByRole('link', { name: 'Open the studio' }).click()
  await expect(page.getByRole('heading', { name: /^Which conversation/ })).toBeVisible()
}

test(
  'a child rehearses a conversation without a microphone, and plays one passage again',
  { tag: '@up' },
  async ({ page }) => {
    test.slow()
    const problems: string[] = []
    page.on('console', (message) => {
      if (message.type() === 'error') problems.push(message.text())
    })
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Basil')
    await closeFor(page, 'Basil')
    await openStudio(page, 'Basil')
    await expect(button(page, SAY)).toHaveCount(0)
    await fits(page)
    const sent: string[] = []
    page.on('request', (request) => {
      if (request.method() !== 'GET') sent.push(request.url())
    })

    await button(page, 'Ask for a book').click()
    await expect(bubble(page)).toHaveText('Hello. What can I do for you?')
    await fits(page)
    await lines(page).nth(1).click()
    await expect(bubble(page)).toHaveText('The volcano shelf? It is near the window.')
    await expect(bubble(page)).toBeFocused()
    await fits(page)
    // The rest with the keyboard.
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await expect(bubble(page)).toHaveText(/^Do you want one with many pictures/)
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await lines(page).nth(2).click()
    await button(page, 'To the end').click()
    await expect(bubble(page)).toHaveText(/^The curtain falls/)
    await fits(page)

    const before = await passages(page).allInnerTexts()
    await button(page, 'Play passage 2 again').click()
    await lines(page).nth(2).click()
    await button(page, 'To the end').click()
    const after = await passages(page).allInnerTexts()
    expect([after[0], after[2]]).toEqual([before[0], before[2]])
    expect(after[1]).toContain('Which one is easier to read?')
    expect(before[1]).not.toContain('Which one is easier to read?')
    expect(sent).toEqual([])
    expect(problems).toEqual([])

    await page.emulateMedia({ media: 'print' })
    await expect(page.locator('.role-cards article')).toHaveCount(2)
    await expect(page.locator('.role-cards article').first()).toBeVisible()
    for (const away of ['.stage', '.score', '.wings', '.studio > header', '.studio > footer']) {
      await expect(page.locator(away)).toBeHidden()
    }
    await page.emulateMedia({ media: null })
    expect((await pagesOf(page)).length).toBeLessThanOrEqual(2)
  },
)

test(
  'a child says a line aloud, and it is played after their yes',
  { tag: '@up' },
  async ({ page, browser }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Clara')
    await closeFor(page, 'Clara')
    await microphones(page).getByRole('button', { name: 'Let Clara say their answers' }).click()
    await expect(microphones(page)).toContainText('Can say their answers. Opened by you')
    const tablet = await browser.newContext({ hasTouch: true })
    const child = await tablet.newPage()
    await watchTracks(child)
    await signIn(child, 'demo-parent')
    await openStudio(child, 'Clara')
    const sounds: string[] = []
    child.on('request', (request) => {
      if (request.method() === 'POST') sounds.push(request.url())
    })
    await button(child, 'Ask for a book').tap()
    await button(child, SAY).tap()
    await expect(child.getByText(OPEN)).toBeVisible()
    expect(await tracks(child)).toEqual(['live'])
    // The sentence is heard from its beginning to its end at least once.
    await child.waitForTimeout(2_300)
    await button(child, 'I have said it').tap()
    await expect(child.locator('.understood .statement')).toHaveText(
      'I heard: Where is the volcano shelf?',
    )
    expect(await tracks(child)).toEqual(['ended'])
    await expect(bubble(child)).toHaveText('Hello. What can I do for you?')
    expect(sounds).toEqual([`http://${at}/api/v1/microphone/line?language=en&scene=library&turn=1`])
    await fits(child)
    await button(child, 'Yes, this is my line').tap()
    await expect(bubble(child)).toHaveText('The volcano shelf? It is near the window.')

    // The same sound is none of the lines of the next passage.
    await button(child, 'Go on').tap()
    await button(child, SAY).tap()
    await expect(child.getByText(OPEN)).toBeVisible()
    await child.waitForTimeout(2_300)
    await button(child, 'I have said it').tap()
    await expect(child.getByText(/^I did not recognise one of the three lines/)).toBeVisible()

    // An adult closes it while the child speaks.
    await button(child, SAY).tap()
    await expect(child.getByText(OPEN)).toBeVisible()
    await microphones(page).getByRole('button', { name: 'Close the microphone of Clara' }).click()
    await expect(child.getByText(/^An adult closed the microphone\./)).toBeVisible()
    await expect(button(child, SAY)).toHaveCount(0)
    expect((await tracks(child)).every((state) => state === 'ended')).toBe(true)
    expect(sounds).toHaveLength(2)
    await tablet.close()
  },
)

test(
  'the listener knows every word of every line, in both languages',
  { tag: '@up' },
  async ({ page, browser }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Hugo')
    await closeFor(page, 'Hugo')
    await microphones(page).getByRole('button', { name: 'Let Hugo say their answers' }).click()
    await expect(microphones(page)).toContainText('Can say their answers. Opened by you')
    const child = await (await browser.newContext()).newPage()
    await signIn(child, 'demo-parent')
    await openStudio(child, 'Hugo')
    // It refuses a line with a word that it could never hear, so silence is enough to ask.
    const told = await child.evaluate(async () => {
      const answers: string[] = []
      for (const language of ['en', 'fr'])
        for (const scene of ['library', 'class', 'game'])
          for (const turn of [1, 2, 3]) {
            const answer = await fetch(
              `/api/v1/microphone/line?language=${language}&scene=${scene}&turn=${turn}`,
              { method: 'POST', body: new Uint8Array(16_000) },
            )
            answers.push(`${answer.status} ${await answer.text()}`)
          }
      return answers
    })
    expect(told).toEqual(Array(18).fill('200 {"heard":"nothing"}'))
    await microphones(page).getByRole('button', { name: 'Close the microphone of Hugo' }).click()
    await child.context().close()
  },
)

test(
  'the browser opens the microphone for the lesson and the studio only',
  { tag: '@up' },
  async ({ page }) => {
    for (const [path, allowed] of [
      ['/learn', '(self)'],
      ['/studio', '(self)'],
      ['/', '()'],
      ['/talk', '()'],
      ['/studios', '()'],
    ] as const) {
      const { 'permissions-policy': policy } = (await page.goto(path))?.headers() ?? {}
      expect(policy, path).toContain(`microphone=${allowed}`)
    }
  },
)
