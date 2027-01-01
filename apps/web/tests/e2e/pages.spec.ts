import { readFileSync } from 'node:fs'

import { AxeBuilder } from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { haveChildren, openSpace, outOfScreen, signIn, who } from './person'
import { schoolPage } from './school-page'

// One after the other: the server takes one file at a time from one person, and they share one account.
test.describe.configure({ mode: 'default' })

const button = (page: Page, name: string | RegExp) => page.getByRole('button', { name })
const edge = (page: Page, name: string) => page.getByRole('slider', { name: `${name} edge` })
const folder = (page: Page, name: string) => page.getByRole('region', { name: `Kept for ${name}` })

/** Each test has its own children: the tests run at the same time, and what is kept stays between two runs. */
async function openMat(page: Page, ...names: [string, ...string[]]) {
  await signIn(page, 'demo-parent')
  await openSpace(page)
  await haveChildren(page, ...names)
  await page.getByRole('link', { name: 'Open the folders' }).click()
  await page.getByRole('radio', { name: names[0], exact: true }).check()
  const kept = folder(page, names[0])
  await expect(kept.getByText('Checking…')).toHaveCount(0)
  while (await kept.getByRole('listitem').count()) {
    const before = await kept.getByRole('listitem').count()
    await kept
      .getByRole('button', { name: /^Erase/ })
      .first()
      .click()
    await button(page, 'Yes, erase it').click()
    await expect(kept.getByRole('listitem')).toHaveCount(before - 1)
  }
  return kept
}

const put = async (page: Page, kind: 'image/jpeg' | 'image/png' | 'image/webp', change = same) =>
  page.getByLabel('Choose files').setInputFiles({
    name: 'leo-martin.jpg',
    mimeType: kind,
    buffer: change(await schoolPage(page, kind)),
  })
const same = (content: Buffer) => content

/** What a telephone writes when it was held on its side: "turn me a quarter to the right". */
const heldOnItsSide = (jpeg: Buffer) => {
  const exif = Buffer.from(
    '457869660000' + '4d4d002a00000008' + '0001' + '011200030000000100060000' + '00000000',
    'hex',
  )
  const length = Buffer.from([0xff, 0xe1, 0, exif.length + 2])
  return Buffer.concat([jpeg.subarray(0, 2), length, exif, jpeg.subarray(2)])
}

/** The size and the colours in the four corners of a picture, as somebody sees it. */
const corners = (page: Page, name: string) =>
  page.getByRole('img', { name }).evaluate((canvas: HTMLCanvasElement) => {
    const { width, height } = canvas
    const pen = canvas.getContext('2d')
    const colour = (x: number, y: number) => {
      const [red = 0, green = 0, blue = 0] =
        pen?.getImageData(x * width, y * height, 1, 1).data ?? []
      return [red, green, blue].map((part) => (part > 200 ? 1 : part < 60 ? 0 : '?')).join('')
    }
    const seen = [colour(0.04, 0.04), colour(0.96, 0.04), colour(0.04, 0.96), colour(0.96, 0.96)]
    return { width, height, seen }
  })

// Red, green, blue and yellow: the invented page stands, and nothing of the table is left.
const upright = ['100', '010', '001', '110']

test(
  'a page is turned, cut and kept without what was around it',
  { tag: '@up' },
  async ({ page }) => {
    const kept = await openMat(page, 'Paul')
    await put(page, 'image/jpeg')
    await button(page, 'Turn').click()

    // One touch, a pull with the mouse, then the keyboard alone.
    const picture = page.getByRole('img', { name: 'The page on the mat' })
    const size = await picture.boundingBox()
    if (!size) throw new Error('no picture')
    await picture.click({ position: { x: size.width * 0.1, y: size.height * 0.5 } })
    await expect(edge(page, 'Left')).toHaveValue('10')
    await page.mouse.move(size.x + size.width / 2, size.y)
    await page.mouse.down()
    await page.mouse.move(size.x + size.width / 2, size.y + size.height * 0.2, { steps: 5 })
    await page.mouse.up()
    await edge(page, 'Top').fill('20')
    for (let step = 0; step < 10; step += 1) await edge(page, 'Right').press('ArrowLeft')
    for (let step = 0; step < 20; step += 1) await edge(page, 'Bottom').press('ArrowUp')
    await expect(edge(page, 'Right')).toHaveValue('90')
    await expect(edge(page, 'Bottom')).toHaveValue('80')

    const sent = page.waitForRequest((request) => request.method() === 'POST')
    await button(page, 'Keep it for Paul').press('Enter')
    expect(JSON.stringify((await sent).headers())).not.toContain('martin')
    await expect(page.getByText('It is kept for Paul.')).toBeVisible()
    await kept.getByRole('button', { name: /^See/ }).click()
    await expect(page.getByRole('img', { name: 'The kept page' })).toBeVisible()
    expect(await corners(page, 'The kept page')).toEqual({ width: 960, height: 960, seen: upright })

    const arrives = page.waitForEvent('download')
    await kept.getByRole('button', { name: /^Download/ }).click()
    const file = await arrives
    expect(file.suggestedFilename()).toMatch(/^learniverse-[\da-f-]{36}\.jpg$/)
    expect(
      readFileSync(await file.path())
        .subarray(0, 3)
        .toString('hex'),
    ).toBe('ffd8ff')

    await kept.getByRole('button', { name: /^Erase/ }).click()
    await button(page, 'Yes, erase it').click()
    await expect(kept.getByText('It is erased.')).toBeVisible()
    await page.reload()
    await page.getByRole('radio', { name: 'Paul', exact: true }).check()
    await expect(kept.getByText('Nothing yet.')).toBeVisible()
  },
)

test(
  'a photo of a telephone stands on the mat and in the folder',
  { tag: '@up' },
  async ({ page }) => {
    const kept = await openMat(page, 'Rose')
    await put(page, 'image/jpeg', heldOnItsSide)
    const mat = page.getByRole('img', { name: 'The page on the mat' })
    await expect(mat).toBeVisible()
    expect(await corners(page, 'The page on the mat')).toMatchObject({ width: 1200, height: 1600 })
    await button(page, 'Keep it for Rose').click()
    await kept.getByRole('button', { name: /^See/ }).click()
    await expect(page.getByRole('img', { name: 'The kept page' })).toBeVisible()
    expect(await corners(page, 'The kept page')).toMatchObject({ width: 1200, height: 1600 })
  },
)

test(
  'a page is dropped or pasted, and becomes a type that the server takes',
  { tag: '@up' },
  async ({ page }) => {
    const kept = await openMat(page, 'Yann')
    for (const [gesture, type, name] of [
      ['drop', 'image/webp', 'Photo'],
      ['paste', 'image/png', 'Picture'],
    ] as const) {
      const bytes = [...(await schoolPage(page, type))]
      await page.evaluate(
        ([event, kind, content]) => {
          const carried = new DataTransfer()
          carried.items.add(new File([new Uint8Array(content)], 'x', { type: kind }))
          const options = { bubbles: true, cancelable: true }
          document.body.dispatchEvent(
            event === 'drop'
              ? new DragEvent('drop', { ...options, dataTransfer: carried })
              : new ClipboardEvent('paste', { ...options, clipboardData: carried }),
          )
        },
        [gesture, type, bytes] as const,
      )
      await button(page, 'Keep it for Yann').click()
      await expect(kept.getByText(new RegExp(`^${name},`))).toBeVisible()
    }
  },
)

for (const width of [320, 1440]) {
  test(`the mat fits ${width} px and axe finds nothing`, { tag: '@up' }, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 })
    const kept = await openMat(page, `Zoe ${width}`)
    const clean = async () => {
      expect(await outOfScreen(page)).toEqual([])
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([])
    }
    await clean()
    await put(page, 'image/jpeg')
    await expect(edge(page, 'Top')).toBeVisible()
    await clean()
    await button(page, `Keep it for Zoe ${width}`).click()
    await kept.getByRole('button', { name: /^See/ }).click()
    await expect(page.getByRole('img', { name: 'The kept page' })).toBeVisible()
    await kept.getByRole('button', { name: /^Erase/ }).click()
    await clean()
  })
}

test('a child finds no mat and no folder', { tag: '@up' }, async ({ page }) => {
  await openMat(page, 'Ines')
  await page.getByRole('link', { name: 'Back to my sheet' }).click()
  await who(page).getByRole('button', { name: 'Open Ines', exact: true }).click()
  await expect(page.getByText('An adult keeps it for you.')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Open the folders' })).toHaveCount(0)
  await page.goto('/library/import?lang=en')
  await expect(page.getByText('This is for an adult.')).toBeVisible()
  await expect(page.getByLabel('Choose files')).toHaveCount(0)
})

test.describe('on a telephone', () => {
  test.use({ hasTouch: true, isMobile: true, viewport: { width: 360, height: 780 } })

  test('the camera is offered', { tag: '@up' }, async ({ page }) => {
    await openMat(page, 'Lou')
    const camera = page.getByLabel('Take a photo')
    await expect(camera).toBeVisible()
    await expect(camera).toHaveAttribute('capture', 'environment')
  })
})
