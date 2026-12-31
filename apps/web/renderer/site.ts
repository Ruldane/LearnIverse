import { readdir, readFile } from 'node:fs/promises'
import { extname, join } from 'node:path'

import type { PdfRequest } from './request.ts'

interface Found {
  body: Buffer
  type: string
}

/** The built application, held in memory: no request ever becomes the name of a file. */
export type Site = ReadonlyMap<string, Found>

// This name can never exist (RFC 2606): what is not answered here is answered nowhere.
const ORIGIN = 'http://learniverse.invalid'
const TYPES: Record<string, string> = {
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.woff2': 'font/woff2',
}
const PAGES = {
  worksheet: { shown: '/print', asks: '/api/v1/worksheets/unit_fractions' },
  answers: { shown: '/print/answers', asks: '/api/v1/worksheets/unit_fractions/answers' },
}

export async function readSite(built: string): Promise<Site> {
  const names = await readdir(join(built, 'assets'))
  const assets = names.map(async (name): Promise<[string, Found]> => [
    `/assets/${name}`,
    {
      body: await readFile(join(built, 'assets', name)),
      type: TYPES[extname(name)] ?? 'application/octet-stream',
    },
  ])
  const page = { body: await readFile(join(built, 'index.html')), type: 'text/html' }
  return new Map([['/index.html', page], ...(await Promise.all(assets))])
}

export const addressOf = ({ page, locale, paper }: PdfRequest) =>
  `${ORIGIN}${PAGES[page].shown}?lang=${locale}&paper=${paper}`

/** Everything that Chromium can receive: one page, its files, and the document of this request. */
export function answerTo(address: string, site: Site, request: PdfRequest): Found | undefined {
  const { origin, pathname } = new URL(address)
  if (origin !== ORIGIN) return undefined
  const { shown, asks } = PAGES[request.page]
  if (pathname === shown) return site.get('/index.html')
  if (pathname === asks) {
    return { body: Buffer.from(JSON.stringify(request.document)), type: 'application/json' }
  }
  return pathname.startsWith('/assets/') ? site.get(pathname) : undefined
}
