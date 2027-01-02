import { readFile } from 'node:fs/promises'

import { expect, test, type Page } from '@playwright/test'
import { getDocument } from 'pdfjs-dist/legacy/build/pdf.mjs'

import { makePdf } from '../../renderer/pdf.ts'
import { readSite } from '../../renderer/site.ts'
import { A4, LETTER } from './paper'
import { haveChildren, openSpace, signIn, who } from './person'

/** The size of each page and all the words, as another program reads them. */
async function read(data: Uint8Array) {
  const pdf = await getDocument({ data: new Uint8Array(data), verbosity: 0 }).promise
  const pages = await Promise.all(
    Array.from({ length: pdf.numPages }, async (_, place) => {
      const page = await pdf.getPage(place + 1)
      const { items } = await page.getTextContent()
      const [, , width, height] = page.view
      return {
        size: [width, height].map((side) => Math.round(side ?? 0)),
        text: items.map((item) => ('str' in item ? item.str : '')).join(' '),
      }
    }),
  )
  const flat = (text: string) => text.replace(/\s+/g, ' ')
  return { sizes: pages.map((one) => one.size), text: flat(pages.map((one) => one.text).join(' ')) }
}

async function download(page: Page) {
  const waiting = page.waitForEvent('download')
  await page.getByRole('button', { name: /^(Download the PDF|Télécharger le PDF)$/ }).click()
  const file = await waiting
  return { name: file.suggestedFilename(), data: await readFile(await file.path()) }
}

test('the PDF of the child holds no solution', { tag: '@up' }, async ({ page }) => {
  test.slow()
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, 'Leo')
  await page.goto('/print/answers?lang=en&paper=a4')
  await expect(page.locator('.printed ol strong')).toHaveCount(6)
  const solutions = await page.locator('.printed ol strong').allInnerTexts()
  const key = await download(page)
  expect(key.name).toBe('learniverse-answers-1-en-a4.pdf')
  const printedKey = await read(key.data)
  expect(printedKey.sizes).toEqual([A4])
  for (const solution of solutions) expect(printedKey.text).toContain(solution)

  await page.goto('/print?lang=fr&paper=letter')
  const french = await read((await download(page)).data)
  expect(french.sizes).toEqual([LETTER, LETTER])
  expect(french.text).toContain('Quel morceau est le plus grand ?')

  await page.goto('/')
  await who(page).getByRole('button', { name: 'Open Leo', exact: true }).click()
  await page.getByRole('link', { name: 'Open the worksheet' }).click()
  const sheet = await download(page)
  const printed = await read(sheet.data)
  expect(printed.sizes).toHaveLength(2)
  expect(printed.text).toContain('Colour one part of each strip')
  for (const hidden of [...solutions, 'Leo']) expect(printed.text).not.toContain(hidden)
  expect(sheet.data.toString('latin1')).toContain('Andika')
  const refused = await page.evaluate(async () => {
    const key = '/api/v1/worksheets/unit_fractions/answers/pdf?locale=en&paper=a4'
    return (await fetch(key)).status
  })
  expect(refused).toBe(403)
})

const key = {
  version: 1,
  title: 'Answer key',
  answers: [{ first: 5, second: 3, because: '<img src="http://api:8000/x">' }],
  activity: 'One.',
  together: 'Two.',
}

test('the renderer prints words and never half a sheet', { tag: '@up' }, async () => {
  const site = await readSite('dist')
  const asked = { page: 'answers', locale: 'en', paper: 'a4' } as const
  const { text, sizes } = await read(await makePdf({ ...asked, document: key }, site))
  expect(sizes).toEqual([A4])
  expect(text).toContain('<img src="http://api:8000/x">')
  await expect(makePdf({ ...asked, document: { ...key, answers: [] } }, site)).rejects.toThrow()
  await expect(makePdf({ ...asked, page: 'worksheet', document: key }, site)).rejects.toThrow()
  const withoutFonts = new Map([...site].filter(([name]) => !name.endsWith('.woff2')))
  await expect(makePdf({ ...asked, document: key }, withoutFonts)).rejects.toThrow()
})

test('nothing moved on the sheets', { tag: '@up' }, async ({ page }) => {
  await signIn(page, 'demo-parent')
  await page.emulateMedia({ media: 'print' })
  for (const lang of ['en', 'fr']) {
    // The width between the margins of an A4 sheet: 180 mm, and 267 mm when it lies on its side.
    for (const [name, address, width] of [
      ['worksheet', '/print?world=mat', 680],
      ['worksheet-harbour', '/print?world=harbour', 1009],
      ['worksheet-workshop', '/print?world=workshop', 680],
      ['answers', '/print/answers?', 680],
    ] as const) {
      await page.setViewportSize({ width, height: 900 })
      await page.goto(`${address}&lang=${lang}&paper=a4`)
      await expect(page.locator('.printed')).toBeVisible()
      await expect(page.locator('.printed')).toHaveScreenshot(`${name}-${lang}.png`)
    }
  }
})
