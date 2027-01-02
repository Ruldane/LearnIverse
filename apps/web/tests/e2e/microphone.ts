import { expect, type Page } from '@playwright/test'

export const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
export const microphones = (page: Page) =>
  page.getByRole('region', { name: 'Microphone', exact: true })

/** The tracks that the page opened, as the browser itself knows them. */
export async function watchTracks(page: Page) {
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
export const tracks = (page: Page) =>
  page.evaluate(() =>
    (window as unknown as { tracks: MediaStreamTrack[] }).tracks.map(
      ({ readyState }) => readyState,
    ),
  )

/** What a former run left open is closed first. */
export async function closeFor(page: Page, child: string) {
  const place = microphones(page)
  const close = place.getByRole('button', { name: `Close the microphone of ${child}`, exact: true })
  const open = place.getByRole('button', { name: `Let ${child} try the microphone`, exact: true })
  await expect(close.or(open)).toBeVisible()
  if (await close.isVisible()) await close.click()
  await expect(open).toBeVisible()
}

export async function openLesson(page: Page, child: string) {
  await button(page, `Open ${child}`).click()
  await page.getByRole('link', { name: 'Open the lesson' }).click()
  await expect(page.locator('.statement')).toBeVisible()
}
