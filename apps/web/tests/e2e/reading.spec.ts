import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, signIn } from './person'
import { heldOnItsSide, schoolPage } from './school-page'

interface Reading {
  state: string
  failure: string | null
  pages: { text: string; how: string }[][] | null
}

/** From the page, as the screen that will show a reading. */
const ask = (page: Page, method: string, address: string, type = '', content?: Buffer) =>
  page.evaluate(
    async ({ method, address, type, content }) => {
      const answer = await fetch(address, {
        method,
        headers: type ? { 'Content-Type': type } : {},
        body: content ? new Uint8Array(content) : null,
      })
      const said = await answer.text()
      return { status: answer.status, body: (said ? JSON.parse(said) : null) as unknown }
    },
    { method, address, type, content: content ? [...content] : null },
  )

async function send(page: Page, documents: string, content: Buffer, type: string) {
  const sent = await ask(page, 'POST', documents, type, content)
  expect(sent.status).toBe(201)
  return `${documents}/${(sent.body as { id: string }).id}`
}

async function read(page: Page, address: string) {
  expect((await ask(page, 'POST', `${address}/reading`)).status).toBe(202)
  const now = async () => (await ask(page, 'GET', `${address}/reading`)).body as Reading
  const over = async () => ['completed', 'failed'].includes((await now()).state)
  await expect.poll(over, { timeout: 25_000 }).toBe(true)
  return now()
}

test(
  'the text of a kept page is read by another process, and given to the adult',
  { tag: '@up' },
  async ({ page }) => {
    await signIn(page, 'demo-parent')
    await openSpace(page)
    await haveChildren(page, 'Ines')
    await page.getByRole('link', { name: 'Open the folders' }).click()
    const listed = page.waitForRequest((asked) => asked.url().endsWith('/documents'))
    await page.getByRole('radio', { name: 'Ines', exact: true }).check()
    const documents = (await listed).url()

    // It lies on its side, and the mark of the telephone says how to stand it up.
    const taken = heldOnItsSide(await schoolPage(page, 'image/jpeg'))
    const photo = await send(page, documents, taken, 'image/jpeg')
    const text = (await read(page, photo)).pages?.flat().map((line) => line.text)
    expect(text?.join('\n')).toContain('Exercise 4. Invented page.')

    // A file that no program can open.
    const hollow = Buffer.from('%PDF-1.7\nnothing\n%%EOF\n')
    const closed = await send(page, documents, hollow, 'application/pdf')
    expect(await read(page, closed)).toMatchObject({ failure: 'unreadable', pages: null })

    for (const address of [photo, closed]) {
      expect((await ask(page, 'DELETE', address)).status).toBe(204)
      expect((await ask(page, 'GET', `${address}/reading`)).status).toBe(404)
    }
  },
)
