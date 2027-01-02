import { expect, test, type Page } from '@playwright/test'

import { startAgain } from './lesson'
import { button, closeFor, microphones, openLesson, tracks, watchTracks } from './microphone'
import { haveChildren, openSpace, signIn, startWith } from './person'
import { fits, onTheMat } from './places'

const at = new URL(process.env.BASE_URL ?? 'http://127.0.0.1:8080').host
// The microphone of Chromium for tests plays one file, again and again: a voice made by our own program says
// "I don't know". Nobody is recorded.
test.use({
  launchOptions: {
    args: [
      `--host-resolver-rules=MAP ${at} edge:8080`,
      '--use-fake-device-for-media-stream',
      '--use-fake-ui-for-media-stream',
      `--use-file-for-fake-audio-capture=${import.meta.dirname}/sounds/i-dont-know.wav`,
    ],
  },
})

const SAY = 'Hold and say your answer'
const OPEN = 'The microphone is open. Say your answer.'
const HEARD = 'I heard: I don’t know'

async function letAnswer(page: Page, child: string) {
  const place = microphones(page)
  await place.getByRole('button', { name: `Let ${child} say their answers` }).click()
  await expect(place).toContainText('Can say their answers. Opened by you')
}

test(
  'a child says an answer, reads what was understood, and it counts after their yes',
  { tag: '@up' },
  async ({ page, browser }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Alma')
    await startWith(page, 'Alma', 'What was missed')
    await closeFor(page, 'Alma')
    await microphones(page).getByRole('button', { name: 'Let Alma try the microphone' }).click()
    await expect(microphones(page)).toContainText('Can be tried. Opened by you')

    const tablet = await browser.newContext({ hasTouch: true })
    const child = await tablet.newPage()
    await watchTracks(child)
    await signIn(child, 'demo-parent')
    await openLesson(child, 'Alma')
    await onTheMat(child)
    await startAgain(child)
    // To try is not to answer.
    await expect(button(child, 'Try the microphone')).toBeVisible()
    await expect(button(child, SAY)).toHaveCount(0)

    await letAnswer(page, 'Alma')
    await child.reload()
    await expect(button(child, SAY)).toBeVisible()
    await fits(child)
    const sounds: { address: string; size: number }[] = []
    const answers: unknown[] = []
    child.on('request', (request) => {
      if (request.method() !== 'POST') return
      const { pathname, host } = new URL(request.url())
      if (pathname === '/api/v1/microphone/answer') {
        sounds.push({ address: host, size: request.postDataBuffer()?.length ?? 0 })
      } else answers.push(request.postData())
    })

    // Held with a mouse, until the sentence is over.
    await button(child, SAY).hover()
    await child.mouse.down()
    await expect(child.getByText(OPEN)).toBeVisible()
    await expect
      .poll(() => child.locator('.level .on').count(), { intervals: [50] })
      .toBeGreaterThan(1)
    expect(await tracks(child)).toEqual(['live'])
    await child.waitForTimeout(1_200)
    await child.mouse.up()
    await expect(child.locator('.understood .statement')).toHaveText(HEARD)
    expect(await tracks(child)).toEqual(['ended'])
    await fits(child)
    expect(sounds).toHaveLength(1)
    expect(sounds[0]?.address).toBe(at)
    // Less than seven seconds of plain sound.
    expect(sounds[0]?.size).toBeGreaterThan(16_000)
    expect(sounds[0]?.size).toBeLessThan(224_000)
    expect(answers).toEqual([])

    await button(child, 'No').click()
    await expect(child.getByText('Say it again, or touch your answer.')).toBeVisible()
    await expect(button(child, SAY)).toBeFocused()
    expect(answers).toEqual([])

    // A finger that touches twice.
    await button(child, SAY).tap()
    await expect(child.getByText(OPEN)).toBeVisible()
    await child.waitForTimeout(1_800)
    await button(child, 'I have said it').tap()
    await expect(child.locator('.understood .statement')).toHaveText(HEARD)
    await button(child, 'Yes, this is my answer').tap()
    await expect.poll(() => answers.length).toBe(1)
    expect(JSON.parse(answers[0] as string)).toMatchObject({ answer: 'unsure' })
    await expect(child.locator('.understood')).toHaveCount(0)
    await tablet.close()
  },
)

test(
  'an adult closes it while the child speaks, and nothing leaves the page',
  { tag: '@up' },
  async ({ page, browser }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Theo')
    await startWith(page, 'Theo', 'What was missed')
    await closeFor(page, 'Theo')
    await letAnswer(page, 'Theo')
    const tablet = await browser.newContext()
    const child = await tablet.newPage()
    await watchTracks(child)
    await signIn(child, 'demo-parent')
    await openLesson(child, 'Theo')
    await onTheMat(child)
    await startAgain(child)
    const sounds: string[] = []
    child.on('request', (request) => {
      if (request.url().includes('/microphone/answer')) sounds.push(request.url())
    })
    await button(child, SAY).focus()
    await child.keyboard.press('Enter')
    await expect(child.getByText(OPEN)).toBeVisible()
    await expect(button(child, 'Listen')).toHaveAttribute('aria-disabled', 'true')
    await microphones(page).getByRole('button', { name: 'Close the microphone of Theo' }).click()
    await expect(child.getByText(/^An adult closed the microphone\./)).toBeVisible()
    await expect(button(child, SAY)).toHaveCount(0)
    expect(await tracks(child)).toEqual(['ended'])
    expect(sounds).toEqual([])
    await fits(child)
    await tablet.close()
  },
)
