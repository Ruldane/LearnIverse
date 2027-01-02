import type { Page } from '@playwright/test'

/** In points, upright. */
export const A4 = [595, 842]
export const LETTER = [612, 792]

/** What the printer would receive: the size of each page, in points. */
export async function pagesOf(page: Page) {
  // The letters of another font are wider: nobody prints before those of the page are there.
  await page.evaluate(async () => await document.fonts.ready)
  const pdf = (await page.pdf({ preferCSSPageSize: true })).toString('latin1')
  return [...pdf.matchAll(/\/MediaBox\s*\[\s*0 0 ([\d.]+) ([\d.]+)\s*\]/g)].map((found) =>
    found.slice(1).map((size) => Math.round(Number(size))),
  )
}
