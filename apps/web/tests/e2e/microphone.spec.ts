import { expect, test, type Page } from '@playwright/test'

import { fits, onTheMat, places } from './places'
import { haveChildren, openSpace, outOfScreen, signIn } from './person'

const at = new URL(process.env.BASE_URL ?? 'http://127.0.0.1:8080').host
// Chromium has a microphone of its own for tests, that beeps each second. Nobody is recorded.
// Without a window, it cannot ask a person: the second argument says yes, where the page may ask.
test.use({
  launchOptions: {
    args: [
      `--host-resolver-rules=MAP ${at} edge:8080`,
      '--use-fake-device-for-media-stream',
      '--use-fake-ui-for-media-stream',
    ],
  },
})

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const microphones = (page: Page) => page.getByRole('region', { name: 'Microphone', exact: true })

/** The tracks that the page opened, as the browser itself knows them. */
async function watchTracks(page: Page) {
  await page.addInitScript(() => {
    const tracks: MediaStreamTrack[] = []
    Object.defineProperty(window, 'tracks', { value: tracks })
    // Missing on a page that is not safe.
    if (!('mediaDevices' in navigator)) return
    const { mediaDevices } = navigator
    const ask = mediaDevices.getUserMedia.bind(mediaDevices)
    mediaDevices.getUserMedia = async (wish) => {
      const stream = await ask(wish)
      tracks.push(...stream.getTracks())
      return stream
    }
  })
}
const tracks = (page: Page) =>
  page.evaluate(() =>
    (window as unknown as { tracks: MediaStreamTrack[] }).tracks.map(
      ({ readyState }) => readyState,
    ),
  )

/** What a former run left open is closed first. */
async function closeFor(page: Page, child: string) {
  const place = microphones(page)
  const close = place.getByRole('button', { name: `Close the microphone of ${child}` })
  const open = place.getByRole('button', { name: `Let ${child} try the microphone` })
  await expect(close.or(open)).toBeVisible()
  if (await close.isVisible()) await close.click()
  await expect(open).toBeVisible()
}

async function openLesson(page: Page, child: string) {
  await button(page, `Open ${child}`).click()
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  await expect(page.locator('.statement')).toBeVisible()
}

test(
  'an adult opens the microphone for one child, and takes it back in the middle of the lesson',
  { tag: '@up' },
  async ({ page, browser }) => {
    test.slow()
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Axel', 'Jade')
    await closeFor(page, 'Axel')
    await closeFor(page, 'Jade')

    const tablet = await browser.newContext()
    const child = await tablet.newPage()
    await watchTracks(child)
    const broken: string[] = []
    child.on('console', (message) => message.type() === 'error' && broken.push(message.text()))
    await signIn(child, 'demo-parent')
    await openLesson(child, 'Axel')
    await onTheMat(child)
    const tries = button(child, 'Try the microphone')
    const answered = child.waitForResponse(/api\/v1\/microphone$/)
    await child.reload()
    expect(await (await answered).json()).toEqual({ allows: 'nothing' })
    await expect(button(child, 'Listen')).toBeVisible()
    await expect(tries).toHaveCount(0)

    const open = microphones(page).getByRole('button', { name: 'Let Axel try the microphone' })
    await open.focus()
    await page.keyboard.press('Enter')
    const close = microphones(page).getByRole('button', { name: 'Close the microphone of Axel' })
    await expect(close).toBeFocused()
    await expect(microphones(page)).toContainText('Can be tried. Opened by you')
    await expect(
      microphones(page).getByRole('button', { name: 'Let Jade try the microphone' }),
    ).toBeVisible()
    for (const width of [320, 768, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await outOfScreen(page)).toEqual([])
    }

    await child.reload()
    const asked: { address: string; body: string | null }[] = []
    child.on('request', (request) =>
      asked.push({ address: new URL(request.url()).pathname, body: request.postData() }),
    )
    await tries.focus()
    await child.keyboard.press('Enter')
    await expect(child.getByText('It works: the microphone hears you.')).toBeVisible()
    await expect
      .poll(() => child.locator('.level .on').count(), { intervals: [50] })
      .toBeGreaterThan(1)
    expect(await tracks(child)).toEqual(['live'])

    // The lesson goes on meanwhile.
    for (const place of ['At the harbour', 'On the mat']) {
      await places(child).getByRole('button', { name: place }).click()
    }
    expect(await tracks(child)).toEqual(['live'])
    const began = Date.now()
    await close.click()
    await expect(child.getByText(/^An adult closed the microphone\./)).toBeVisible()
    expect(Date.now() - began).toBeLessThan(3_500)
    expect(await tracks(child)).toEqual(['ended'])
    await expect(child.locator('button', { hasText: 'microphone' })).toHaveCount(0)
    await fits(child)
    // Questions to the server, without a sound in them.
    const about = asked.filter(({ address }) => address === '/api/v1/microphone')
    expect(about.length).toBeGreaterThan(1)
    expect(about.every(({ body }) => body === null)).toBe(true)
    expect(asked.filter(({ body }) => (body?.length ?? 0) > 200)).toEqual([])
    expect(broken).toEqual([])
    await tablet.close()
  },
)

test(
  'a child stops the microphone, and nobody answers for the adult',
  { tag: '@up' },
  async ({ page }) => {
    await watchTracks(page)
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Jules')
    await closeFor(page, 'Jules')
    await microphones(page).getByRole('button', { name: 'Let Jules try the microphone' }).click()
    await expect(
      microphones(page).getByRole('button', { name: 'Close the microphone of Jules' }),
    ).toBeVisible()
    await openLesson(page, 'Jules')
    await button(page, 'Try the microphone').click()
    await expect(button(page, 'Stop the microphone')).toBeVisible()
    await expect(page.locator('.level')).toBeVisible()
    await fits(page)
    await button(page, 'Stop the microphone').click()
    await expect(button(page, 'Try the microphone')).toBeFocused()
    expect(await tracks(page)).toEqual(['ended'])

    await button(page, 'Try the microphone').click()
    await expect(page.getByText('It works: the microphone hears you.')).toBeVisible()
    await page.context().setOffline(true)
    await expect(page.getByText(/^We cannot check now that an adult said yes/)).toBeVisible()
    expect(await tracks(page)).toEqual(['ended', 'ended'])
    await fits(page)
    await page.context().setOffline(false)
    await expect(page.locator('.statement')).toBeVisible()
  },
)

test(
  'the browser opens the microphone for the lesson only, and the camera for no page',
  { tag: '@up' },
  async ({ page }) => {
    const opens = () =>
      page.evaluate(async () => {
        const one = async (wish: MediaStreamConstraints) => {
          try {
            const stream = await navigator.mediaDevices.getUserMedia(wish)
            stream.getTracks().forEach((track) => track.stop())
            return 'open'
          } catch (fault) {
            return (fault as Error).name
          }
        }
        return [await one({ audio: true }), await one({ video: true })]
      })
    await page.goto('/')
    expect(await opens()).toEqual(['NotAllowedError', 'NotAllowedError'])
    await page.goto('/learn?lang=en')
    expect(await opens()).toEqual(['open', 'NotAllowedError'])
  },
)
