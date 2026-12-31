import { chromium, type Browser } from 'playwright'

import type { PdfRequest } from './request.ts'
import { addressOf, answerTo, type Site } from './site.ts'

const STEP_MS = 5_000
// After the start of Chromium, so 13 seconds in all. The API waits 15.
const DEADLINE_MS = 8_000

/** One new browser for each file: nothing of a document stays for the next one. */
export async function makePdf(request: PdfRequest, site: Site): Promise<Uint8Array> {
  const browser = await chromium.launch({ timeout: STEP_MS })
  // Closing the browser ends the step that waits, whatever it is.
  const late = setTimeout(() => void browser.close(), DEADLINE_MS)
  try {
    return await print(browser, request, site)
  } finally {
    clearTimeout(late)
    await browser.close()
  }
}

async function print(browser: Browser, request: PdfRequest, site: Site) {
  const context = await browser.newContext({ serviceWorkers: 'block', acceptDownloads: false })
  context.setDefaultTimeout(STEP_MS)
  await context.route('**/*', (route) => {
    const found = answerTo(route.request().url(), site, request)
    return found
      ? route.fulfill({ body: found.body, contentType: found.type })
      : route.abort('blockedbyclient')
  })
  const page = await context.newPage()
  await page.emulateMedia({ media: 'print' })
  await page.goto(addressOf(request))
  // The page shows a sheet only when the document is whole.
  await page.locator('article.printed').waitFor()
  const lettersMissing = await page.evaluate(async () => {
    await document.fonts.ready
    return [...document.fonts].some((font) => font.status === 'error')
  })
  if (lettersMissing) throw new Error('the letters of the application are missing')
  return page.pdf({ preferCSSPageSize: true, tagged: true })
}
