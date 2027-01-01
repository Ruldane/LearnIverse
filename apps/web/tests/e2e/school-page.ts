import type { Page } from '@playwright/test'

/** An invented page on a brown table, lying on its side as a telephone often gives it. Its corners have four colours. */
export async function schoolPage(page: Page, kind: 'image/jpeg' | 'image/png' | 'image/webp') {
  const bytes = await page.evaluate(async (type) => {
    const canvas = document.createElement('canvas')
    canvas.width = 1600
    canvas.height = 1200
    const pen = canvas.getContext('2d')
    if (!pen) throw new Error('no canvas')
    pen.fillStyle = '#7a4a24'
    pen.fillRect(0, 0, 1600, 1200)
    // Turned a quarter to the right, the page stands: left 10 %, right 90 %, top 20 %, bottom 80 %.
    pen.translate(320, 1080)
    pen.rotate(-Math.PI / 2)
    pen.fillStyle = '#ffffff'
    pen.fillRect(0, 0, 960, 960)
    pen.fillStyle = '#23306b'
    pen.font = '48px sans-serif'
    pen.fillText('Exercise 4. Invented page.', 120, 200)
    for (let line = 0; line < 9; line += 1) pen.fillRect(120, 290 + line * 70, 720, 3)
    const corners = {
      '#ff0000': [0, 0],
      '#00ff00': [880, 0],
      '#0000ff': [0, 880],
      '#ffff00': [880, 880],
    }
    for (const [colour, [x = 0, y = 0]] of Object.entries(corners)) {
      pen.fillStyle = colour
      pen.fillRect(x, y, 80, 80)
    }
    const made = await new Promise<Blob | null>((done) => canvas.toBlob(done, type, 0.95))
    return [...new Uint8Array((await made?.arrayBuffer()) ?? new ArrayBuffer(0))]
  }, kind)
  return Buffer.from(bytes)
}

/** An invented exercise, printed upright. Each line is as high as on a real sheet that fills the photo. */
export async function printedPage(page: Page, lines: readonly string[]) {
  const bytes = await page.evaluate(async (texts) => {
    const canvas = document.createElement('canvas')
    canvas.width = 1500
    canvas.height = 2100
    const pen = canvas.getContext('2d')
    if (!pen) throw new Error('no canvas')
    pen.fillStyle = '#ffffff'
    pen.fillRect(0, 0, 1500, 2100)
    pen.fillStyle = '#111111'
    pen.font = '40px sans-serif'
    for (const [at, text] of texts.entries()) pen.fillText(text, 140, 240 + at * 110)
    const made = await new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/jpeg', 0.95))
    return [...new Uint8Array((await made?.arrayBuffer()) ?? new ArrayBuffer(0))]
  }, lines)
  return Buffer.from(bytes)
}

/** An invented booklet, as a school sends it: one sheet for each list of lines, each sheet in its own ink. */
export async function printedPdf(page: Page, sheets: { ink: string; lines: readonly string[] }[]) {
  const desk = await page.context().newPage()
  await desk.setContent(
    sheets
      .map(
        ({ ink, lines }) =>
          `<section style="break-after: page; color: ${ink}; font: 14px/3 sans-serif">${lines
            .map((text) => `<div>${text}</div>`)
            .join('')}</section>`,
      )
      .join(''),
  )
  const paper = await desk.pdf({ format: 'A4', margin: { top: '2cm', left: '2cm', right: '2cm' } })
  await desk.close()
  return paper
}

/** What a telephone writes when it was held on its side: "turn me a quarter to the right". */
export const heldOnItsSide = (jpeg: Buffer) => {
  const exif = Buffer.from(
    '457869660000' + '4d4d002a00000008' + '0001' + '011200030000000100060000' + '00000000',
    'hex',
  )
  const length = Buffer.from([0xff, 0xe1, 0, exif.length + 2])
  return Buffer.concat([jpeg.subarray(0, 2), length, exif, jpeg.subarray(2)])
}
