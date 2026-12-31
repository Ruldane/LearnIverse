import { createServer, type IncomingMessage, type ServerResponse } from 'node:http'

import { readRequest, type PdfRequest } from './request.ts'

const MAX_BYTES = 256_000
// Each one is a browser. More would be slower for everybody, so the next one is refused at once.
const AT_ONCE = 2

type Make = (request: PdfRequest) => Promise<Uint8Array>

/** `POST /pdf` with a document. No address, no cookie and no right is understood here. */
export function createRenderer(make: Make) {
  let making = 0

  async function answer(request: IncomingMessage, response: ServerResponse) {
    if (request.method === 'GET' && request.url === '/health') return end(response, 200)
    if (request.method !== 'POST' || request.url !== '/pdf') return end(response, 404)
    const text = await read(request)
    if (text === null) return end(response.setHeader('Connection', 'close'), 413)
    const asked = readRequest(text)
    if (!asked) return end(response, 400)
    if (making >= AT_ONCE) return end(response, 503)
    making += 1
    const start = performance.now()
    // Only what was chosen, never a word of the document.
    const said = `${asked.page} ${asked.locale} ${asked.paper}`
    try {
      const pdf = await make(asked)
      console.log(`made ${said} in ${Math.round(performance.now() - start)} ms`)
      response.setHeader('Content-Type', 'application/pdf')
      end(response, 200, pdf)
    } catch (error) {
      console.log(`failed ${said}: ${error instanceof Error ? error.name : 'unknown'}`)
      end(response, 500)
    } finally {
      making -= 1
    }
  }

  return createServer({ requestTimeout: 5_000 }, (request, response) => {
    // Only a connection that was cut while reading arrives here.
    answer(request, response).catch(() => response.destroy())
  })
}

const end = (response: ServerResponse, status: number, body?: Uint8Array) => {
  response.statusCode = status
  response.end(body)
}

async function read(request: IncomingMessage) {
  const pieces: Buffer[] = []
  let size = 0
  for await (const piece of request as AsyncIterable<Buffer>) {
    size += piece.length
    if (size > MAX_BYTES) return null
    pieces.push(piece)
  }
  return Buffer.concat(pieces).toString('utf8')
}
