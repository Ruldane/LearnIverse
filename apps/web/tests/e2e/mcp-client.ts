import { createServer, type Server } from 'node:http'
import { connect as dial, createServer as relay, type AddressInfo } from 'node:net'

import {
  Client,
  StreamableHTTPClientTransport,
  type OAuthClientProvider,
  type OAuthDiscoveryState,
  type StoredOAuthTokens,
} from '@modelcontextprotocol/client'

const PUBLIC = process.env.BASE_URL ?? 'http://127.0.0.1:8080'
const MCP = new URL('/mcp', PUBLIC)

/** Only the browser knows that the public address leads to the proxy. This gives the same address to a program. */
export const openRelay = () =>
  new Promise<() => void>((resolve) => {
    const server = relay((here) => {
      const there = dial(8080, 'edge')
      here.pipe(there).pipe(here)
      here.on('error', () => there.destroy())
      there.on('error', () => here.destroy())
    })
    server.listen(Number(new URL(PUBLIC).port), '127.0.0.1', () =>
      resolve(() => void server.close()),
    )
  })

/** An application on the computer of the adult: it listens on a free port, and opens a page in the browser. */
export class Assistant implements OAuthClientProvider {
  signInPage: URL | undefined
  #listener: Server | undefined
  #back: URLSearchParams | undefined
  #tokens: StoredOAuthTokens | undefined
  #place: OAuthDiscoveryState | undefined
  #verifier = ''
  #waiting: StreamableHTTPClientTransport | undefined

  static async start() {
    const assistant = new Assistant()
    assistant.#listener = createServer((request, response) => {
      assistant.#back = new URL(request.url ?? '/', PUBLIC).searchParams
      response.end('Go back to the application.')
    })
    await new Promise<void>((resolve) => assistant.#listener?.listen(0, '127.0.0.1', resolve))
    return assistant
  }

  async connect() {
    const client = new Client({ name: 'learniverse-test', version: '1' })
    this.#waiting = new StreamableHTTPClientTransport(MCP, { authProvider: this })
    await client.connect(this.#waiting)
    return client
  }

  /** After the page came back here with a code. */
  async finish() {
    if (!this.#back) throw new Error('the browser did not come back')
    await this.#waiting?.finishAuth(this.#back)
  }

  stop() {
    this.#listener?.close()
  }

  get redirectUrl() {
    const { port } = this.#listener?.address() as AddressInfo
    return `http://127.0.0.1:${port}/callback`
  }

  readonly clientMetadata = { client_name: 'Test', redirect_uris: [] }
  clientInformation = () => ({ client_id: 'learniverse-assistant' })
  tokens = () => this.#tokens
  saveTokens = (tokens: StoredOAuthTokens) => void (this.#tokens = tokens)
  redirectToAuthorization = (url: URL) => void (this.signInPage = url)
  saveCodeVerifier = (verifier: string) => void (this.#verifier = verifier)
  codeVerifier = () => this.#verifier
  saveDiscoveryState = (place: OAuthDiscoveryState) => void (this.#place = place)
  discoveryState = () => this.#place
}
